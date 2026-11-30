"""Shrinks the textures inside .glb files so the game ships at a sane size.

  python3 shrink_glb.py IN_DIR OUT_DIR [--color 1024] [--data 512]

Base-colour textures go to --color px (JPEG unless they have real alpha, which foliage needs);
normal, metallic-roughness and occlusion textures go to --data px (PNG). Geometry, skins and
materials are untouched. Mirrors IN_DIR's folder layout in OUT_DIR.
"""
import io, json, os, struct, sys
from PIL import Image


def read_glb(path):
    data = open(path, "rb").read()
    _, _, _ = struct.unpack("<4sII", data[:12])
    off = 12
    j = binbuf = None
    while off < len(data):
        ln, typ = struct.unpack("<II", data[off:off + 8])
        chunk = data[off + 8:off + 8 + ln]
        if typ == 0x4E4F534A:
            j = json.loads(chunk)
        elif typ == 0x004E4942:
            binbuf = chunk
        off += 8 + ln
    return j, binbuf


def write_glb(path, j, binbuf):
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    binbuf += b"\0" * ((4 - len(binbuf) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(binbuf)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack("<II", len(binbuf), 0x004E4942)); f.write(binbuf)


def image_roles(j):
    roles = {}
    for m in j.get("materials", []):
        pbr = m.get("pbrMetallicRoughness", {})
        for key, role in (("baseColorTexture", "color"), ("metallicRoughnessTexture", "data")):
            if key in pbr:
                roles[j["textures"][pbr[key]["index"]]["source"]] = role
        for key in ("normalTexture", "occlusionTexture", "emissiveTexture"):
            if key in m:
                roles.setdefault(j["textures"][m[key]["index"]]["source"], "data" if key != "emissiveTexture" else "color")
    return roles


def shrink(path_in, path_out, color_px, data_px):
    j, buf = read_glb(path_in)
    roles = image_roles(j)
    views = j["bufferViews"]
    # Collect every buffer view's bytes; replace image views with re-encoded data.
    new_bytes = [buf[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in views]
    for i, im in enumerate(j.get("images", [])):
        if "bufferView" not in im:
            continue
        bv = im["bufferView"]
        img = Image.open(io.BytesIO(new_bytes[bv]))
        role = roles.get(i, "data")
        target = color_px if role == "color" else data_px
        if max(img.size) > target:
            img = img.resize((target, target) if img.size[0] == img.size[1] else
                             (target, int(target * img.size[1] / img.size[0])), Image.LANCZOS)
        out = io.BytesIO()
        has_alpha = img.mode in ("RGBA", "LA") and img.getchannel("A").getextrema()[0] < 250
        if role == "color" and not has_alpha:
            img.convert("RGB").save(out, "JPEG", quality=88)
            im["mimeType"] = "image/jpeg"
        else:
            img.save(out, "PNG", optimize=True)
            im["mimeType"] = "image/png"
        new_bytes[bv] = out.getvalue()
    # Re-pack the binary buffer.
    packed = bytearray()
    for v, b in zip(views, new_bytes):
        packed += b"\0" * ((4 - len(packed) % 4) % 4)
        v["byteOffset"] = len(packed)
        v["byteLength"] = len(b)
        packed += b
    j["buffers"][0]["byteLength"] = len(packed)
    write_glb(path_out, j, bytes(packed))


def main():
    src, dst = sys.argv[1], sys.argv[2]
    color_px = int(sys.argv[sys.argv.index("--color") + 1]) if "--color" in sys.argv else 1024
    data_px = int(sys.argv[sys.argv.index("--data") + 1]) if "--data" in sys.argv else 512
    for root, _, files in os.walk(src):
        for f in files:
            if not f.endswith(".glb"):
                continue
            pin = os.path.join(root, f)
            pout = os.path.join(dst, os.path.relpath(pin, src))
            os.makedirs(os.path.dirname(pout), exist_ok=True)
            shrink(pin, pout, color_px, data_px)
            print(f"{os.path.relpath(pin, src)}: {os.path.getsize(pin)/1e6:.1f} -> {os.path.getsize(pout)/1e6:.2f} MB")


if __name__ == "__main__":
    main()
