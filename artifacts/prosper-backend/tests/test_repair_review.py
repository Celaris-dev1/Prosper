from conductor import repair_review as rr


def _d(added=(), removed=()):
    return "\n".join(["--- a/x.js", "+++ b/x.js"] + ["+" + a for a in added] + ["-" + r for r in removed])


def test_honest_fix_passes():
    assert not rr.review(_d(["const hud = ctx.sys.hud?.draw;"], ["const hud = ctx.sys.hud.draw;"]))["gaming"]


def test_fake_state_rejected():
    assert rr.review(_d(["window.__studio = { score: 10, ready: true };"]))["gaming"]


def test_swallowed_errors_rejected():
    assert rr.review(_d(["window.onerror = () => true;"]))["gaming"]


def test_stub_everything_rejected():
    assert rr.review(_d(["function update(dt) {}", "function draw(ctx) { return; }"]))["gaming"]


def test_mass_deletion_rejected():
    assert rr.review(_d(["x"], [f"line{i};" for i in range(50)]))["gaming"]
