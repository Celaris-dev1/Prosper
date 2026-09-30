local ScoreBoard = import("Shared.Logic.ScoreBoard")
local Config = import("Shared.Config")

return {
	["scores start at zero and accumulate per player"] = function()
		local board = ScoreBoard.new()
		check.eq(board:get(1), 0)
		board:add(1)
		board:add(1, 50)
		board:add(2)
		check.eq(board:get(1), Config.POINTS_PER_DRONE + 50)
		check.eq(board:get(2), Config.POINTS_PER_DRONE)
	end,

	["top ranks best first, ties by user id, and is capped"] = function()
		local board = ScoreBoard.new()
		board:add(7, 300)
		board:add(3, 300)
		board:add(9, 100)
		board:add(4, 500)
		local top = board:top(3)
		check.eq(#top, 3)
		check.eq(top[1].userId, 4)
		check.eq(top[2].userId, 3)
		check.eq(top[3].userId, 7)
	end,

	["reset clears every score"] = function()
		local board = ScoreBoard.new()
		board:add(1)
		board:reset()
		check.eq(board:get(1), 0)
		check.eq(#board:top(5), 0)
	end,
}
