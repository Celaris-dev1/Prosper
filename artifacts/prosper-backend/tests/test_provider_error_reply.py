from core.llm import provider_error_reply


def test_error_notice_is_not_an_answer():
    assert provider_error_reply("\n\n[An error occurred. Reference: chat_1791339690109_9yrzs4gws at 2026-10-07T02:21:55.523Z]")
    assert provider_error_reply("[Error occurred. Reference: abc123]")


def test_normal_replies_are_kept():
    assert not provider_error_reply("")
    assert not provider_error_reply("=== FILE: a.ts ===\nexport const x = 1\n=== END FILE ===")
    assert not provider_error_reply("An error occurred in the game when the player dies; handle it with a retry. " * 20)
    assert not provider_error_reply("Reference: this is a normal sentence about an error")
