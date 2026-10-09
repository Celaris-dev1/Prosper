import json
import struct

from conductor.asset_fetcher.kits3d import retarget_glb_image


def _glb(path, uri):
    js = json.dumps({"asset": {"version": "2.0"}, "images": [{"uri": uri}]}).encode()
    js += b" " * (-len(js) % 4)
    binc = b"\x00" * 8
    rest = struct.pack("<I", len(binc)) + b"BIN\x00" + binc
    path.write_bytes(b"glTF" + struct.pack("<I", 2) + struct.pack("<I", 20 + len(js) + len(rest))
                     + struct.pack("<I", len(js)) + b"JSON" + js + rest)


def test_retarget_rewrites_uri_and_keeps_binary_chunk(tmp_path):
    g = tmp_path / "tree.glb"
    _glb(g, "Textures/colormap.png")
    assert retarget_glb_image(g, "Textures/colormap.png", "Textures/survival-kit-colormap.png")
    b = g.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    assert n % 4 == 0 and struct.unpack("<I", b[8:12])[0] == len(b)
    assert json.loads(b[20:20 + n])["images"][0]["uri"] == "Textures/survival-kit-colormap.png"
    assert b.endswith(b"BIN\x00" + b"\x00" * 8)
    assert not retarget_glb_image(g, "Textures/colormap.png", "x.png")
