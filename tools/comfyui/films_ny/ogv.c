/* A silent Ogg Theora film, from a yuv4mpeg one of 4:2:0. Neither Homebrew's ffmpeg nor OpenCV's writes Theora, so pack.py
   calls this:

       ogv IN.y4m OUT.ogv QUALITY KEYFRAME [FROM BETTER]

   QUALITY is 0 to 63, and there is a whole picture at least every KEYFRAME pictures. From picture FROM on the quality is BETTER.

   It is built once, into out/, which git ignores. libtheora is 1.2.0 (`brew install theora`, or its source from xiph.org):

       cc -O2 -o out/ogv ogv.c $(pkg-config --cflags --libs theoraenc ogg)
*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <theora/theoraenc.h>

static void write_pages(ogg_stream_state *stream, FILE *out, int flush)
{
	ogg_page page;
	while (flush ? ogg_stream_flush(stream, &page) : ogg_stream_pageout(stream, &page)) {
		fwrite(page.header, 1, page.header_len, out);
		fwrite(page.body, 1, page.body_len, out);
	}
}

static int fail(const char *why)
{
	fprintf(stderr, "ogv: %s\n", why);
	return 1;
}

int main(int count, char **args)
{
	if (count != 5 && count != 7)
		return fail("IN.y4m OUT.ogv QUALITY KEYFRAME [FROM BETTER]");
	FILE *in = fopen(args[1], "rb"), *out = fopen(args[2], "wb");
	char line[256];
	if (!in || !out || !fgets(line, sizeof line, in) || strncmp(line, "YUV4MPEG2", 9))
		return fail("no yuv4mpeg film");
	int width = 0, height = 0, rate = 0, per = 1;
	for (char *word = strtok(line, " \n"); word; word = strtok(0, " \n")) {
		if (*word == 'W') width = atoi(word + 1);
		if (*word == 'H') height = atoi(word + 1);
		if (*word == 'F') sscanf(word + 1, "%d:%d", &rate, &per);
	}
	if (width < 1 || height < 1 || rate < 1 || per < 1 || width % 2 || height % 2)
		return fail("a film of an odd size, or without a rate");

	/* Theora's pictures are whole blocks of 16; what the film's own leaves over is its edge drawn out. */
	th_info info;
	th_info_init(&info);
	info.frame_width = (width + 15) & ~15;
	info.frame_height = (height + 15) & ~15;
	info.pic_width = width;
	info.pic_height = height;
	info.fps_numerator = rate;
	info.fps_denominator = per;
	info.aspect_numerator = info.aspect_denominator = 1;
	info.colorspace = TH_CS_UNSPECIFIED;
	info.pixel_fmt = TH_PF_420;
	info.target_bitrate = 0;
	info.quality = atoi(args[3]);
	ogg_uint32_t keyframe = atoi(args[4]);
	info.keyframe_granule_shift = 0;
	while ((1u << info.keyframe_granule_shift) < keyframe)
		info.keyframe_granule_shift++;
	th_enc_ctx *encoder = th_encode_alloc(&info);
	if (!encoder)
		return fail("libtheora does not take it");
	th_encode_ctl(encoder, TH_ENCCTL_SET_KEYFRAME_FREQUENCY_FORCE, &keyframe, sizeof keyframe);
	int thorough = 0;
	th_encode_ctl(encoder, TH_ENCCTL_SET_SPLEVEL, &thorough, sizeof thorough);

	ogg_stream_state stream;
	ogg_packet packet;
	th_comment comment;
	ogg_stream_init(&stream, 1);
	th_comment_init(&comment);
	for (int first = 1; th_encode_flushheader(encoder, &comment, &packet) > 0; first = 0) {
		ogg_stream_packetin(&stream, &packet);
		if (first)
			write_pages(&stream, out, 1);
	}
	write_pages(&stream, out, 1);

	th_ycbcr_buffer planes;
	for (int p = 0; p < 3; p++) {
		planes[p].width = planes[p].stride = p ? info.frame_width / 2 : info.frame_width;
		planes[p].height = p ? info.frame_height / 2 : info.frame_height;
		planes[p].data = calloc(planes[p].stride, planes[p].height);
	}
	int more = fgets(line, sizeof line, in) != 0;
	int from = count == 7 ? atoi(args[5]) : -1, better = count == 7 ? atoi(args[6]) : 0;
	for (int picture = 0; more; picture++) {
		if (picture == from && th_encode_ctl(encoder, TH_ENCCTL_SET_QUALITY, &better, sizeof better))
			return fail("libtheora does not change its quality");
		for (int p = 0; p < 3; p++) {
			int wide = p ? width / 2 : width, high = p ? height / 2 : height, stride = planes[p].stride;
			for (int y = 0; y < planes[p].height; y++) {
				unsigned char *row = planes[p].data + y * stride;
				if (y >= high)
					memcpy(row, planes[p].data + (high - 1) * stride, stride);
				else if (fread(row, 1, wide, in) != (size_t)wide)
					return fail("the film stops in the middle of a picture");
				else
					memset(row + wide, row[wide - 1], stride - wide);
			}
		}
		more = fgets(line, sizeof line, in) != 0;
		if (th_encode_ycbcr_in(encoder, planes))
			return fail("libtheora does not take a picture");
		while (th_encode_packetout(encoder, !more, &packet) > 0) {
			ogg_stream_packetin(&stream, &packet);
			write_pages(&stream, out, 0);
		}
	}
	write_pages(&stream, out, 1);
	return fclose(out) ? fail("the film is not written") : 0;
}
