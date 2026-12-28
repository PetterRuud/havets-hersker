extends SceneTree

## The branch under income and spending, seen on the real game: this round, then those past.
## A round's own money and trades are what the books gained in it; eleven past ones are kept.
## It needs nothing of the original's.

var _failed := false


func _fail(message: String) -> void:
	push_error("FAIL " + message)
	_failed = true


func _initialize() -> void:
	var world := World.new()
	world.apply_chart({})
	Balance.time_fact = 0.5
	world.calendar_start = 1511 * 12 + 8
	world.calendar_rounds = 0
	world.earn("goods_sale", 100)
	world.log_trade("sold", "luxury|neutral", 12, 100)
	world._turn_the_calendar()
	world.earn("goods_sale", 7)
	var spans: Array = world.book_round_spans()
	if str(spans[0]) != "16. 9. - 16. 9. 1511" or str(spans[1]) != "1. 9. - 15. 9. 1511":
		_fail("spans %s" % str(spans))
		return
	if int(world.book_round(0)["earn"].get("goods_sale", 0)) != 7:
		_fail("this round %s" % str(world.book_round(0)))
		return
	var past: Dictionary = world.book_round(1)
	if int(past["earn"].get("goods_sale", 0)) != 100 or not (past["trade"]["sold"] as Dictionary).has("luxury|neutral"):
		_fail("past round %s" % str(past))
		return
	for turn in 20:
		world._turn_the_calendar()
	if world.book_round_spans().size() != 12:
		_fail("kept %d" % world.book_round_spans().size())
		return
	world.book_support("france", 40)
	if int(world.books["earn"].get("support_france", 0)) != 40 or int(world.books["month_support"].get("france", 0)) != 40:
		_fail("support")
		return
	print("book_rounds ok")
	quit(1 if _failed else 0)
