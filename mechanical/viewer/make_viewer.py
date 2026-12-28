"""Packs the model, the board and three.js into one offline HTML file.  usage: make_viewer.py MESH_DIR THREE_PACKAGE_DIR"""
import base64, json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); d, t = sys.argv[1:3]
b64 = lambda b: base64.b64encode(b).decode()
mod = lambda p, *subs: "data:text/javascript;base64," + b64(__import__("functools").reduce(lambda s, r: s.replace(*r), subs, open(f"{t}/{p}").read()).encode())
s = open(f"{H}/template.html").read()
s = s.replace("@@THREE@@", mod("build/three.module.min.js")).replace("@@BGU@@", mod("examples/jsm/utils/BufferGeometryUtils.js")).replace("@@ORBIT@@", mod("examples/jsm/controls/OrbitControls.js"))
s = s.replace("@@GLTF@@", mod("examples/jsm/loaders/GLTFLoader.js", ("'../utils/BufferGeometryUtils.js'", "'bgu'"))).replace("@@ROOM@@", mod("examples/jsm/environments/RoomEnvironment.js"))
meta = dict(fan=json.load(open(f"{d}/fan.json")), bin=b64(open(f"{d}/fan.bin", "rb").read()), board=b64(open(f"{d}/board-light.glb", "rb").read()))
open(f"{H}/../fan-3d-viewer.html", "w").write(s.replace("@@META@@", json.dumps(meta)))
print("viewer", round(os.path.getsize(f"{H}/../fan-3d-viewer.html") / 1e6, 1), "MB")
