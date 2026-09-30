--!strict
-- Scores by user id, with a best-first ranking.
local Config = require(script.Parent.Parent.Config)

local ScoreBoard = {}
ScoreBoard.__index = ScoreBoard

export type Board = typeof(setmetatable({} :: { scores: { [number]: number } }, ScoreBoard))

function ScoreBoard.new(): Board
	return setmetatable({ scores = {} }, ScoreBoard)
end

function ScoreBoard.add(self: Board, userId: number, points: number?)
	self.scores[userId] = (self.scores[userId] or 0) + (points or Config.POINTS_PER_DRONE)
end

function ScoreBoard.get(self: Board, userId: number): number
	return self.scores[userId] or 0
end

function ScoreBoard.reset(self: Board)
	table.clear(self.scores)
end

function ScoreBoard.top(self: Board, n: number): { { userId: number, score: number } }
	local list = {}
	for userId, score in self.scores do
		table.insert(list, { userId = userId, score = score })
	end
	table.sort(list, function(a, b)
		if a.score ~= b.score then
			return a.score > b.score
		end
		return a.userId < b.userId
	end)
	local out = {}
	for i = 1, math.min(n, #list) do
		out[i] = list[i]
	end
	return out
end

return ScoreBoard
