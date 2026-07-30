extends Node

signal party_created(player: Player, leader_id: int)
signal member_joined(player: Player, leader_id: int)
signal member_list_updated(members: Array[Dictionary])
signal member_left(player: Player, leader_id: int)

type PartyMember = {
	user_id: int,
	name: String,
	health_percent: float
}

var parties: Dictionary = {}

func create_party(leader: Player):
	parties[leader.user_id] = {
		leader_id = leader.user_id,
		members = [{user_id = leader.user_id, name = leader.name, health_percent = 100}]
	}
	party_created.emit(leader, leader.user_id)

func join_party(inviter: Player, invitee: Player):
	var party = parties.get(inviter.user_id)
	if party == null: return
	
	party.members.append({
		user_id = invitee.user_id,
		name = invitee.name,
		health_percent = 100
	})
	
	member_joined.emit(invitee, inviter.user_id)
	member_list_updated.emit(party.members)

func leave_party(player: Player):
	var party = parties.get(player.user_id)
	if party == null: return
	
	for i in range(party.members.size()):
		if party.members[i].user_id == player.user_id:
			party.members.remove_at(i)
			break
	
	if party.members.is_empty():
		parties.erase(player.user_id)
	else:
		member_list_updated.emit(party.members)