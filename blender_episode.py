import bpy
import json
import math
import os
import sys
from mathutils import Vector

def arg_value(flag, default):
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return args[args.index(flag) + 1] if flag in args else default

timeline_path = os.path.abspath(arg_value("--timeline", "work/timeline.json"))
output_prefix = os.path.abspath(arg_value("--output", "work/frames/frame_"))
with open(timeline_path, encoding="utf-8") as f:
    episode = json.load(f)

FPS = int(episode.get("render_fps", 12))
WIDTH = int(episode.get("width", 480))
HEIGHT = int(episode.get("height", 270))
duration = float(episode["duration"])
cast = episode["cast"]
timeline = episode["timeline"]
os.makedirs(os.path.dirname(output_prefix), exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def mat(name, color, rough=0.62):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    return m

def sphere(name, loc, scale, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.shade_smooth()
    o.data.materials.append(material)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o

def make_character(ch, x):
    species = ch.get("species", "bear")
    palette = {
        "panda": ((0.92,.92,.90),(.10,.10,.13),(.08,.08,.10)),
        "lion": ((.92,.57,.20),(.98,.78,.42),(.35,.15,.06)),
        "monkey": ((.48,.25,.13),(.88,.66,.42),(.25,.10,.05)),
        "fox": ((.92,.32,.10),(.98,.80,.62),(.30,.10,.04)),
        "pig": ((.95,.55,.62),(.98,.78,.80),(.55,.20,.27)),
        "duck": ((.98,.78,.12),(.98,.90,.48),(.95,.35,.05)),
        "mouse": ((.52,.52,.58),(.82,.78,.80),(.25,.20,.25)),
        "rabbit": ((.88,.78,.75),(.98,.90,.85),(.40,.22,.24)),
        "bear": ((.48,.28,.16),(.78,.58,.40),(.22,.12,.07)),
        "cat": ((.82,.62,.40),(.96,.82,.62),(.28,.18,.12)),
        "puppy": ((.68,.42,.22),(.90,.72,.48),(.25,.13,.06)),
    }
    body_c, belly_c, accent_c = palette.get(species, palette["bear"])
    body = mat(ch["id"]+"_body", body_c)
    belly = mat(ch["id"]+"_belly", belly_c)
    accent = mat(ch["id"]+"_accent", accent_c)
    dark = mat(ch["id"]+"_dark", (.035,.025,.035), .28)
    white = mat(ch["id"]+"_white", (1,.98,.90), .22)
    mouthmat = mat(ch["id"]+"_mouth", (.12,.015,.025), .4)
    root = bpy.data.objects.new(ch.get("name", ch["id"])+"_root", None)
    bpy.context.collection.objects.link(root)
    root.location = (x, 0, 0)
    sphere(ch["id"]+"_torso", (x,0,1.15), (.52,.40,.66), body, root)
    sphere(ch["id"]+"_belly", (x,-.345,1.16), (.31,.075,.40), belly, root)
    sphere(ch["id"]+"_head", (x,-.02,2.22), (.66,.52,.62), body, root)
    if species in ("rabbit", "cat", "fox", "puppy"):
        for side in (-1,1):
            ear_scale = (.17,.15,.52) if species=="rabbit" else (.19,.14,.34)
            ear = sphere(ch["id"]+"_ear"+str(side),(x+side*.40,-.01,2.88),ear_scale,accent,root)
            if species=="fox":
                ear.rotation_euler[1]=side*.18
    elif species in ("panda","bear","lion","monkey","mouse"):
        for side in (-1,1):
            sphere(ch["id"]+"_ear"+str(side),(x+side*.53,-.01,2.60),(.20,.16,.22),accent,root)
    elif species=="duck":
        sphere(ch["id"]+"_bill",(x,-.58,2.12),(.25,.18,.12),accent,root)
    eyes=[]
    for side in (-1,1):
        sphere(ch["id"]+"_eye"+str(side),(x+side*.24,-.49,2.30),(.075,.045,.105),dark,root)
        sphere(ch["id"]+"_glint"+str(side),(x+side*.26,-.535,2.34),(.025,.018,.03),white,root)
        arm=sphere(ch["id"]+"_arm"+str(side),(x+side*.58,-.01,1.40),(.16,.18,.39),body,root)
        arm.rotation_euler[1]=side*.55
        eyes.append(arm)
    mouth=sphere(ch["id"]+"_mouth",(x,-.555,2.00),(.12,.035,.045),mouthmat,root)
    sphere(ch["id"]+"_footL",(x-.25,-.02,.55),(.23,.30,.14),accent,root)
    sphere(ch["id"]+"_footR",(x+.25,-.02,.55),(.23,.30,.14),accent,root)
    return {"root":root,"mouth":mouth,"arms":eyes,"x":x,"id":ch["id"]}

spacing=1.65
characters={}
for i,ch in enumerate(cast):
    x=(i-(len(cast)-1)/2)*spacing
    characters[ch["id"]]=make_character(ch,x)

# Stage elements are swapped visually by each scene's setting and mood.
floor_mat=mat("stage_floor",(.16,.42,.22))
back_mat=mat("stage_back",(.22,.42,.68))
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,.42))
floor=bpy.context.object
floor.data.materials.append(floor_mat)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,4,5), rotation=(math.radians(90),0,0))
back=bpy.context.object
back.data.materials.append(back_mat)
wood=mat("tree_wood",(.28,.14,.07))
leaf=mat("tree_leaf",(.12,.48,.20))
for tx in (-5,5):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.18, depth=1.8, location=(tx,1,1.3))
    bpy.context.object.data.materials.append(wood)
    sphere("tree_crown",(tx,1,2.5),(.8,.65,.8),leaf)

bpy.ops.object.camera_add(location=(0,-11,3.5))
cam=bpy.context.object
target=Vector((0,0,1.65))
cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.lens=48
scene=bpy.context.scene
scene.camera=cam

def light(name, loc, power, color, size):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l=bpy.context.object
    l.name=name
    l.data.energy=power
    l.data.color=color
    l.data.shape="DISK"
    l.data.size=size
    l.rotation_euler=(Vector((0,0,1.6))-l.location).to_track_quat("-Z","Y").to_euler()
light("key",(-4,-5,7),700,(1,.78,.60),5)
light("fill",(4,-3,5),450,(.62,.78,1),4)
light("rim",(0,3,6),800,(1,.58,.30),3)

scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
if hasattr(scene,"eevee"):
    scene.eevee.taa_render_samples=4
scene.render.resolution_x=WIDTH
scene.render.resolution_y=HEIGHT
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGB"
scene.render.fps=FPS
scene.render.use_file_extension=True
scene.render.filepath=output_prefix
scene.world.color=(.18,.18,.18)
scene.view_settings.view_transform="Standard"

settings_colors={
 "garden":((.16,.42,.22),(.22,.42,.68)),
 "forest":((.08,.28,.12),(.08,.22,.16)),
 "beach":((.82,.68,.38),(.20,.58,.78)),
 "room":((.42,.28,.20),(.24,.18,.38)),
}
mood_colors={
 "day":((.16,.42,.22),(.22,.42,.68)),
 "sunset":((.55,.25,.12),(.25,.18,.48)),
 "night":((.06,.08,.18),(.04,.06,.16)),
 "rain":((.20,.25,.32),(.22,.30,.40)),
 "rainbow":((.20,.48,.30),(.30,.48,.68)),
}

def active_scene(t):
    for i,sc in enumerate(timeline):
        if sc["t0"] <= t < sc["t1"] or i==len(timeline)-1:
            return i,sc
    return len(timeline)-1,timeline[-1]

frames=max(1,int(math.ceil(duration*FPS)))
for frame in range(1,frames+1):
    t=(frame-1)/FPS
    idx,sc=active_scene(t)
    floor_c,back_c=mood_colors.get(sc.get("mood","day"),settings_colors.get(sc.get("setting","garden"),settings_colors["garden"]))
    if sc.get("mood","day")=="day":
        floor_c,back_c=settings_colors.get(sc.get("setting","garden"),settings_colors["garden"])
    floor_mat.diffuse_color=(*floor_c,1)
    floor_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(*floor_c,1)
    back_mat.diffuse_color=(*back_c,1)
    back_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(*back_c,1)
    speaker=None
    mouth_value=0.0
    action="none"
    emotion="happy"
    for item in sc.get("items",[]):
        if item["start"] <= t < item["end"]:
            speaker=item["who"]
            action=item.get("action","none")
            emotion=item.get("emotion","happy")
            env=item.get("env",[0.0])
            ei=min(len(env)-1,max(0,int((t-item["start"])*24)))
            mouth_value=float(env[ei]) if env else 0.0
            break
    for ci,ch in enumerate(cast):
        obj=characters[ch["id"]]
        is_speaking=(ch["id"]==speaker)
        phase=t*5+ci*1.4
        bob=.045*math.sin(phase)+(0.06*abs(math.sin(t*9)) if is_speaking else 0)
        if action=="jump" and is_speaking:
            bob += .30*abs(math.sin(t*7))
        obj["root"].location.z=bob
        obj["root"].rotation_euler[1]=(.07*math.sin(phase) if is_speaking else 0)
        obj["mouth"].scale.z=.045 + (.15*min(1.0,mouth_value*1.8) if is_speaking else 0)
        for arm_i,arm in enumerate(obj["arms"]):
            arm.rotation_euler[1]=(-1 if arm_i==0 else 1)*(.5 + (.45*abs(math.sin(t*8)) if is_speaking else .08*math.sin(phase)))
    if speaker in characters:
        focus=characters[speaker]["x"]
        cam.location.x += (focus*.35-cam.location.x)*.08
    else:
        cam.location.x += (0-cam.location.x)*.08
    cam.rotation_euler=(Vector((cam.location.x*.25,0,1.65))-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.frame_set(frame)
    scene.render.filepath=output_prefix+("%06d.png"%frame)
    bpy.ops.render.render(write_still=True)
