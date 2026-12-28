class_name Diplomacy
extends RefCounted

## The three treaties of the handbook (2, 3.4): the trade treaty (nation +0x303e: buy from
## the partner's warehouses), the peace treaty (+0x3042: no attacks on each other's fleets
## or ports) and the cooperation treaty (+0x3046: enter the partner's closed ports).
## Offers go to the partner's inbox (+0x304a / +0x304e / +0x3052) and cancellations to
## +0x3056 / +0x305a / +0x305e; they are delivered at the end of the round
## (FUN_000a9950). FUN_0014c500 makes a computer nation's offers and cancellations.

const KINDS: Array[String] = ["trade", "peace", "coop"]
const NAMES := {"trade": "trade treaty", "peace": "peace treaty", "coop": "cooperation treaty"}
# FUN_0014c500: an offer is made on random(100) < 10.
const OFFER_CHANCE := 10
# The wants tests agree to everything before month 24.
const OPEN_MONTHS := 24
const POOR_GOLD := 150000
const RICH_GOLD := 5000000
# FUN_0014c0d0: between computer nations only above difficulty 1.
const COOP_DIFFICULTY := 1


# INFO.TXT, the texts of the treaty board and question, in English.
const INFO_KEYS := {"peace": "FV", "trade": "HV", "coop": "KV"}
const OFFERED := {
	"peace": "%s wishes to live in peace with you! Do you accept the offer?",
	"trade": "%s wishes to trade with you! Do you accept the offer?",
	"coop": "%s offers a cooperation! Do you accept the offer?",
}
const ENDED := {
	"peace": "%s has cancelled the peace treaty and now stands against you as an enemy.",
	"trade": "%s has cancelled the trade treaty and breaks off all trade with you.",
	"coop": "%s has cancelled the cooperation and denies you support in its harbors.",
}
const REFUSED := {
	"peace": "%s has refused the peace offer and remains your enemy!",
	"trade": "%s has refused the trade offer and still denies you trade in goods!",
	"coop": "%s has refused a cooperation and denies you support in its harbors.",
}
const ACCEPTED := {
	"peace": "%s has accepted the peace offer and signed the treaty!",
	"trade": "%s has accepted the trade offer and signed the treaty!",
	"coop": "%s has accepted a cooperation with you and signed the treaty!",
}


static func countries(world: World) -> Array:
	var out: Array = []
	for index in 4:
		var owner := Balance.owner_for(index)
		if Planner.in_play(world, owner):
			out.append(owner)
	return out


static func has(world: World, owner: String, kind: String, partner: String) -> bool:
	return partner in (world.treaties.get(owner, {}) as Dictionary).get(kind, [])


## FUN_0010a6b0: each nation in play starts with a trade and a peace treaty with every other, and
## nothing else; seen on the real game's treaty board in a new game.
static func start_treaties(world: World) -> void:
	var owners: Array = ["player"]
	owners.append_array(world.nations.keys())
	for owner in owners:
		world.treaties[owner] = {"trade": [], "peace": [], "coop": []}
	for owner in owners:
		for partner in owners:
			if owner != partner:
				_mark(world, str(owner), "trade", str(partner), true)
				_mark(world, str(owner), "peace", str(partner), true)


static func clear_treaties(world: World) -> void:
	for owner in world.treaties.keys():
		for kind in world.treaties[owner].keys():
			(world.treaties[owner][kind] as Array).clear()


static func _mark(world: World, owner: String, kind: String, partner: String, on: bool) -> void:
	if not world.treaties.has(owner):
		world.treaties[owner] = {"trade": [], "peace": [], "coop": []}
	# A computer nation keeps the same lists, so its fleets can read them.
	if world.nations.has(owner):
		world.nations[owner]["treaties"] = world.treaties[owner]
	var list: Array = world.treaties[owner][kind]
	if on and partner not in list:
		list.append(partner)
	elif not on:
		list.erase(partner)


## FUN_000d0a20 into the partner's inbox.
static func send(world: World, from: String, to: String, kind: String, cancel: bool) -> void:
	for item in world.treaty_inbox:
		if item["from"] == from and item["to"] == to and item["kind"] == kind and item["cancel"] == cancel:
			return
	world.treaty_inbox.append({"from": from, "to": to, "kind": kind, "cancel": cancel})


## FUN_0014c500 for a computer nation: for each other country in play, it cancels each
## treaty its wants test no longer holds, and on random(100) < 10 offers each one it
## does not have and wants.
static func make_offers(world: World, owner: String) -> void:
	for partner in countries(world):
		if partner == owner:
			continue
		for kind in KINDS:
			if has(world, owner, kind, partner) and not wants(world, owner, kind, partner):
				send(world, owner, partner, kind, true)
		if world._roll(100) >= OFFER_CHANCE:
			continue
		for kind in KINDS:
			if not has(world, owner, kind, partner) and wants(world, owner, kind, partner):
				send(world, owner, partner, kind, false)


## FUN_000a9950 for every nation, in the cursor's order (the tests and a whole month at once).
static func deliver(world: World) -> void:
	var order: Array = []
	for index in 4:
		order.append("player" if index == Balance.player_nation else Balance.owner_for(index))
	for to: String in order:
		if not Seats.parked(world, to):
			deliver_to(world, to)


## FUN_000a9950 (1.3 0x8e8e0) for one nation, at its own round start (0x8f350, called from the
## cursor's step at 0x8f70b): its own inboxes alone, the offers of peace (+0x304e), trade
## (+0x304a) and cooperation (+0x3052), then the cancellations of peace (+0x305a), trade
## (+0x3056) and cooperation (+0x305e), each lowest sender first (0x12390). The pirates have
## none (0x8e8eb). An offer to a computer is taken when its wants test holds; one to the player
## waits for an answer (FUN_000bc730), posted as a question. A cancellation ends the treaty on
## both sides. The remake's replies to a parked human's own offers come first.
static func deliver_to(world: World, to: String) -> void:
	var mine: Array = []
	var rest: Array = []
	for item: Dictionary in world.treaty_inbox:
		(mine if str(item["to"]) == to else rest).append(item)
	world.treaty_inbox = rest
	mine.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _delivery_key(a) < _delivery_key(b))
	for item: Dictionary in mine:
		_deliver_item(world, item)


const DELIVERY_KINDS: Array[String] = ["peace", "trade", "coop"]


static func _delivery_key(item: Dictionary) -> Array:
	var stage := 0 if item.has("reply") else (2 if bool(item["cancel"]) else 1)
	return [stage, DELIVERY_KINDS.find(str(item["kind"])), Balance.nation_index(str(item["from"]))]


static func _deliver_item(world: World, item: Dictionary) -> void:
	var from := str(item["from"])
	var to := str(item["to"])
	var kind := str(item["kind"])
	if item.has("reply"):
		var taken_up: bool = item["reply"]
		# FUN_000bd090, the refusal, asks song 16 + i % 2 (notes "Music").
		world.treaty_news(["treaty_title", kind, "accepted" if taken_up else "refused"], ["treaty", kind, "Akzeptanz" if taken_up else "Ablehnung", from], "good" if taken_up else "bad", from, -1 if taken_up else 16)
		return
	if bool(item["cancel"]):
		_mark(world, from, kind, to, false)
		_mark(world, to, kind, from, false)
		if to == "player":
			world.treaty_news(["treaty_title", kind, "cancelled"], ["treaty", kind, "Kuendigung", from], "bad", from)
		return
	if to == "player":
		world.reports.append(world.said({
			"title": ["treaty_title", kind, "offered"],
			"body": ["treaty", kind, "Angebot", from],
			"treaty": {"from": from, "kind": kind},
		}))
		# What the answer (Commands.AnswerTreaty) is checked against.
		world.treaty_offers.append({"from": from, "kind": kind})
		return
	var taken := wants(world, to, kind, from)
	if taken:
		sign_treaty(world, from, to, kind)
	# The answer goes into the sender's own news (FUN_00085b80); a parked human reads it at their
	# round.
	if from == "player":
		world.treaty_news(["treaty_title", kind, "accepted" if taken else "refused"], ["treaty", kind, "Akzeptanz" if taken else "Ablehnung", to], "good" if taken else "bad", to, -1 if taken else 16)
	elif Seats.parked(world, from):
		var news := {"title": ["treaty_title", kind, "accepted" if taken else "refused"], "body": ["treaty", kind, "Akzeptanz" if taken else "Ablehnung", to], "mood": "good" if taken else "bad", "board": "treaty", "flag_owner": to}
		if not taken:
			news["box_song"] = 16
		Seats.hold_news(world, from, news)


static func sign_treaty(world: World, a: String, b: String, kind: String) -> void:
	_mark(world, a, kind, b, true)
	_mark(world, b, kind, a, true)


## The player's answer to an offer. Another human hears of it when they sit down.
static func answer(world: World, from: String, kind: String, yes: bool) -> void:
	if yes:
		sign_treaty(world, from, "player", kind)
	if Seats.parked(world, from):
		world.treaty_inbox.append({"from": "player", "to": from, "kind": kind, "cancel": false, "reply": yes})


static func wants(world: World, owner: String, kind: String, partner: String) -> bool:
	match kind:
		"trade":
			return wants_trade(world, owner, partner)
		"peace":
			return wants_peace(world, owner, partner)
		"coop":
			return wants_coop(world, owner, partner)
	return false


## FUN_0014c0d0 (1.3 0xdcd90): never with the pirates. At the level 0x15fc0 gives (3 for a
## human, else the game's), from 3 up: never with a human, and with a computer whenever some
## human holds more ports than this nation. Below 3: with a human only under a peace treaty,
## with a computer only from level 2, then when the partner holds a port and both are falling
## behind (FUN_001089f0).
static func wants_coop(world: World, owner: String, partner: String) -> bool:
	if Balance.nation_index(partner) >= 4:
		return false
	var level := 3 if Planner.human(world, owner) else world.difficulty
	if level >= 3:
		if Planner.human(world, partner):
			return false
		var mine := world.ports_held(owner)
		for index in 4:
			var other := Balance.owner_for(index)
			if other != owner and Planner.human(world, other) and world.ports_held(other) > mine:
				return true
		return false
	if Planner.human(world, partner):
		if not has(world, owner, "peace", partner):
			return false
	elif level <= COOP_DIFFICULTY:
		return false
	return world.ports_held(partner) > 0 and falling_behind(world, owner) and falling_behind(world, partner)


## FUN_0014c1b0 (1.3 0xdce70): yes before month 24, with a cooperation partner, with the
## pirates or the town, when falling behind, or under 150000 gold; no over 5000000 or
## when leading (FUN_00108970). The second temper refuses a partner falling behind or
## under 150000. Then yes when it is the poorest nation, else while it holds fewer than
## half the ports. The wealth goal has its own order (0xdceb5..0xdcf5d).
static func wants_trade(world: World, owner: String, partner: String) -> bool:
	if world.price_word < OPEN_MONTHS or wants_coop(world, owner, partner):
		return true
	if Balance.nation_index(partner) >= 4:
		return true
	if world.goal == Balance.GOAL_WEALTH:
		return _wants_trade_wealth(world, owner, partner)
	var gold := _gold(world, owner)
	if gold > RICH_GOLD:
		return false
	if falling_behind(world, owner) or gold < POOR_GOLD:
		return true
	if PortAI.is_leading(world, owner):
		return false
	if _temper(world, owner) == 1:
		if falling_behind(world, partner) or _gold(world, partner) < POOR_GOLD:
			return false
	if Planner.poorest_nation(world) == Balance.nation_index(owner):
		return true
	return world.ports_held(owner) < world.ports.size() >> 1


## 1.3 0xdcec0..0xdcf5d, the trade test under the wealth goal: yes under 150000 gold; no when
## the partner leads; yes when falling behind or the poorest; the second temper, leading itself,
## refuses a partner falling behind or under 150000; then yes while it holds fewer than half the
## ports. There is no cap on its own gold.
static func _wants_trade_wealth(world: World, owner: String, partner: String) -> bool:
	if _gold(world, owner) < POOR_GOLD:
		return true
	if PortAI.is_leading(world, partner):
		return false
	if falling_behind(world, owner):
		return true
	if Planner.poorest_nation(world) == Balance.nation_index(owner):
		return true
	if _temper(world, owner) == 1 and PortAI.is_leading(world, owner):
		if falling_behind(world, partner) or _gold(world, partner) < POOR_GOLD:
			return false
	return world.ports_held(owner) < world.ports.size() >> 1


## FUN_0014c390: yes before month 24 or with a cooperation partner. No while one of its war
## fleets is bound for the partner's port. Yes when
## falling behind; the second temper refuses when leading or when the partner falls
## behind. Yes when it is the most wronged (FUN_000dbcf0), no when the partner is the one it
## resents most (FUN_000dbba0), else while it holds fewer than half the ports.
static func wants_peace(world: World, owner: String, partner: String) -> bool:
	if world.price_word < OPEN_MONTHS or wants_coop(world, owner, partner):
		return true
	# 1.3 0xdd076..0xdd118: each war fleet first runs its whole war chooser (0xdd0ba, 0xe2400 =
	# FUN_00011540, with its merges, fights and courses: no dry run), then, not waiting, is asked
	# for the port its attack choosers would pick now (0x122b80, FUN_00111650: FUN_00110ed0, else
	# FUN_00111300 by odds).
	var fleets: Array = FleetAI.nation_fleets(world.nations.get(owner, {}))
	for fleet: Dictionary in fleets.duplicate():
		if int(fleet.get("role", 0)) != Planner.ORDER_WAR or not fleets.has(fleet):
			continue
		if world.nations.has(owner) and not Seats.parked(world, owner):
			# The chooser's wait is the fleet's +0x24e, which stays until the month clears it
			# (FleetAI._phases).
			fleet["waiting"] = false
			FleetAI.war_turn(world, owner, fleet)
			if bool(fleet.get("waiting", false)):
				fleet["stranded"] = true
		if not fleets.has(fleet) or (fleet.get("ships", []) as Array).is_empty() or bool(fleet.get("stranded", false)):
			continue
		var fill := FleetAI.reach(world, fleet)
		var pick := FleetAI.attack_port(world, owner, fleet, fill)
		if pick.is_empty():
			pick = FleetAI.odds_port(world, owner, fleet, fill)
		if not pick.is_empty() and str(pick.get("owner", "")) == partner:
			return false
	if falling_behind(world, owner):
		return true
	if _temper(world, owner) == 1:
		if PortAI.is_leading(world, owner) or falling_behind(world, partner):
			return false
	if world.most_wronged() == owner:
		return true
	if world.worst_foe(owner) == partner:
		return false
	return world.ports_held(owner) < world.ports.size() >> 1


## FUN_0012acc0 (kept per month by FUN_001089f0, 1.3 0x95cf0): from month 24, against the most
## ports P and wealth W of the other countries, a nation with 2 × its ports at most P, P over 7
## and less wealth than W, or no more ports than P and at most 2W / 3 in wealth; under the
## wealth goal the second needs only the wealth (0x95db9). The wealth is the month's kept one
## (0x18c30). Most readers take it as the nation step found it (0x11e070, World.standing); the
## raid asks it afresh (0x982ad, behind_now).
static func falling_behind(world: World, owner: String) -> bool:
	return world.standing(owner, false)


static func behind_now(world: World, owner: String) -> bool:
	if world.price_word < OPEN_MONTHS or not Planner.in_play(world, owner):
		return false
	var most_ports := 0
	var most_wealth := 0
	for index in 4:
		var other := Balance.owner_for(index)
		if other == owner:
			continue
		most_ports = maxi(most_ports, world.ports_held(other))
		if Planner.in_play(world, other):
			most_wealth = maxi(most_wealth, world.kept_wealth(other))
	var ports := world.ports_held(owner)
	var wealth := world.kept_wealth(owner)
	if ports * 2 <= most_ports and most_ports > 7 and wealth < most_wealth:
		return true
	if world.goal == Balance.GOAL_WEALTH:
		return wealth <= most_wealth * 2 / 3
	return ports <= most_ports and wealth <= most_wealth * 2 / 3


static func _gold(world: World, owner: String) -> int:
	if owner == "player":
		return world.gold
	return int(world.nations.get(owner, {}).get("gold", 0))


static func _temper(world: World, owner: String) -> int:
	return int(world.nations.get(owner, {}).get("temper", 0))


## INFO.TXT [FVAblehnungTitel] and the like. A treaty box keeps ["treaty_title", kind, happened]
## and ["treaty", kind, part, owner] (World.say), so one still waiting follows the language.
static func treaty_title(kind: String, happened: String) -> String:
	var part: String = {"accepted": "AkzeptanzTitel", "refused": "AblehnungTitel", "offered": "AngebotTitel", "cancelled": "KuendigungTitel"}.get(happened, "")
	var said := GameText.text("INFO", str(INFO_KEYS[kind]) + part)
	if said != "":
		return said
	var name := str(NAMES[kind])
	return "%s%s %s" % [name[0].to_upper(), name.substr(1), happened]


## The treaty's text in INFO.TXT, with the nation for the #. The rules' own tests have no text.
static func treaty_text(kind: String, part: String, owner: String) -> String:
	var said := GameText.text("INFO", str(INFO_KEYS[kind]) + part)
	if said != "":
		return said.replace("#", _name(owner))
	var table: Dictionary = {"Angebot": OFFERED, "Kuendigung": ENDED, "Ablehnung": REFUSED, "Akzeptanz": ACCEPTED}[part]
	return str(table[kind]) % _name(owner)


static func _name(owner: String) -> String:
	var index := Balance.nation_index(owner)
	return Balance.nation_names[index] if index >= 0 else owner


## 0xad844, the treaty board's tick: each country's protection goes from the player's
## gold to the country's (FUN_000d91c0 books it as the player's "Gebühr Protektion",
## FUN_000d91a0 as the country's "Protektion durch"). Nothing in the computer nations'
## choices reads it.
static func pay_protections(world: World, amounts: Dictionary) -> void:
	for partner in amounts.keys():
		var amount := mini(int(amounts[partner]), world.gold)
		if amount <= 0 or not world.nations.has(partner):
			continue
		world.pay("protection", amount)
		var nation: Dictionary = world.nations[partner]
		nation["gold"] = int(nation.get("gold", 0)) + amount
		nation["protection_received"] = int(nation.get("protection_received", 0)) + amount
		# Only a human reads it, and only another human can pay: 0xad89d is the one caller.
		if Seats.parked(world, partner):
			var waiting: Dictionary = nation.get("support_waiting", {})
			var payer: String = Balance.NATION_IDS[world.human_nation]
			waiting[payer] = int(waiting.get(payer, 0)) + amount
			nation["support_waiting"] = waiting
