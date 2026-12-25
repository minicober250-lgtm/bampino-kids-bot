import bpy
import math
import os
import sys

def arg_value(flag, default):
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return args[args.index(flag) + 1] if flag in args else default

output = os.path.abspath(arg_value("--output", "work/preview_silent.mp4"))
os.makedirs(os.path.dirname(output), exist_ok=True)

# Blender renders numbered PNG frames; FFmpeg encodes the final MP4 in the workflow.
# Clean scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def material(name, color, roughness=0.48, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat

def uv(name, loc, scale, mat, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(mat)
    if parent:
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()
    return ob

def cylinder(name, loc, radius, depth, mat, parent=None, rotation=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=depth, location=loc, rotation=rotation)
    ob=bpy.context.object
    ob.name=name
    ob.data.materials.append(mat)
    if parent:
        ob.parent=parent
        ob.matrix_parent_inverse=parent.matrix_world.inverted()
    return ob

def make_character(name, x, body_color, belly_color, accent_color):
    body=material(name+"_body", body_color)
    belly=material(name+"_belly", belly_color)
    accent=material(name+"_accent", accent_color)
    dark=material(name+"_eyes", (0.035,0.025,0.04), 0.25)
    white=material(name+"_eye_glint", (1.0,0.98,0.9), 0.2)
    mouthmat=material(name+"_mouth", (0.10,0.018,0.035), 0.35)
    root=bpy.data.objects.new(name+"_root", None)
    bpy.context.collection.objects.link(root)
    root.location=(x,0,0)
    uv(name+"_body",(x,0,1.45),(0.68,0.48,0.82),body,root)
    uv(name+"_belly",(x,-0.405,1.42),(0.40,0.10,0.52),belly,root)
    uv(name+"_head",(x,-0.03,2.55),(0.83,0.63,0.77),body,root)
    uv(name+"_earL",(x-0.56,0.0,3.12),(0.25,0.22,0.42),accent,root)
    uv(name+"_earR",(x+0.56,0.0,3.12),(0.25,0.22,0.42),accent,root)
    for side in (-1,1):
        uv(name+"_eye_"+str(side),(x+side*0.30,-0.60,2.69),(0.105,0.07,0.15),dark,root)
        uv(name+"_glint_"+str(side),(x+side*0.30-0.025,-0.665,2.74),(0.035,0.025,0.05),white,root)
    mouth=uv(name+"_mouth",(x,-0.657,2.35),(0.15,0.045,0.055),mouthmat,root)
    uv(name+"_nose",(x,-0.67,2.48),(0.11,0.07,0.075),accent,root)
    for side in (-1,1):
        arm=uv(name+"_arm_"+str(side),(x+side*0.68,-0.02,1.75),(0.22,0.24,0.53),body,root)
        arm.rotation_euler[1]=side*0.48
        arm.keyframe_insert(data_path="rotation_euler", frame=1)
        arm.rotation_euler[1]=side*0.48 + (0.75 if side==1 else -0.15)
        arm.keyframe_insert(data_path="rotation_euler", frame=42)
        arm.rotation_euler[1]=side*0.48
        arm.keyframe_insert(data_path="rotation_euler", frame=82)
    for side in (-1,1):
        uv(name+"_foot_"+str(side),(x+side*0.34,-0.03,0.78),(0.30,0.38,0.20),accent,root)
    return root,mouth

hero, hero_mouth=make_character("Bambino", -1.45, (0.96,0.46,0.19), (1.0,0.77,0.48), (0.16,0.55,0.82))
friend, friend_mouth=make_character("Lulu", 1.45, (0.78,0.37,0.66), (1.0,0.72,0.84), (0.98,0.78,0.18))

# A simple colorful 3D garden stage
floor=material("soft_grass",(0.12,0.38,0.20))
back=material("backdrop",(0.12,0.28,0.43))
wood=material("tree_trunk",(0.30,0.15,0.08))
leaf=material("tree_leaves",(0.18,0.55,0.25))
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,0.55))
bpy.context.object.data.materials.append(floor)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,4,8), rotation=(math.radians(90),0,0))
bpy.context.object.data.materials.append(back)
for tx in (-4.4,4.4):
    cylinder("garden_tree_trunk",(tx,1.0,1.65),0.22,2.2,wood)
    uv("garden_tree_crown",(tx,1.0,3.0),(0.95,0.7,0.95),leaf)

# Floating decorative flowers
flower=material("flower_gold",(1.0,0.70,0.10))
for i, fx in enumerate((-3.4,-2.9,2.9,3.4)):
    uv("flower_"+str(i),(fx,-0.2,0.72),(0.12,0.12,0.12),flower)

# Camera and cinematic lighting
bpy.ops.object.camera_add(location=(0,-12.8,4.0))
cam=bpy.context.object
cam.name="Camera"
target=bpy.data.objects.new("CameraTarget",None)
bpy.context.collection.objects.link(target)
target.location=(0,0,2.0)
direction=target.location-cam.location
cam.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
cam.data.lens=48
bpy.context.scene.camera=cam

def area(name, loc, power, color, size, target_point):
    bpy.ops.object.light_add(type="AREA", location=loc)
    light=bpy.context.object
    light.name=name
    light.data.energy=power
    light.data.color=color
    light.data.shape="DISK"
    light.data.size=size
    light.rotation_euler=(Vector(target_point)-light.location).to_track_quat("-Z","Y").to_euler()
    return light

from mathutils import Vector
area("Key softbox",(-4,-6,8),950,(1.0,0.78,0.60),6,(0,0,2))
area("Fill softbox",(5,-4,5),700,(0.55,0.75,1.0),5,(0,0,2))
area("Rim light",(0,3,7),1100,(1.0,0.55,0.25),4,(0,0,2))

scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
if hasattr(scene, "eevee"):
    scene.eevee.taa_render_samples = 16
scene.render.resolution_x=960
scene.render.resolution_y=540
scene.render.resolution_percentage=100
scene.render.fps=24
scene.frame_start=1
scene.frame_end=192
scene.world.color=(0.12,0.12,0.12)
scene.view_settings.view_transform="Standard"
scene.view_settings.look="Medium High Contrast"
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGB"
scene.render.filepath=output
scene.render.use_file_extension=True

# Two characters take turns speaking; mouth opens only during each turn.
def animate_mouth(mouth, start, end):
    for frame, scale_z in ((1,0.055),(start,0.055),(start+3,0.24),(start+6,0.055),(start+9,0.22),
                           (start+12,0.055),(end-3,0.23),(end,0.055),(193,0.055)):
        mouth.scale.z=scale_z
        mouth.keyframe_insert(data_path="scale", frame=max(1,min(193,frame)))
animate_mouth(hero_mouth, 12, 88)
animate_mouth(friend_mouth, 96, 174)
for frame in range(1,193,12):
    scene.frame_set(frame)
    hero.location.z=0.05*math.sin(frame*0.12)
    hero.keyframe_insert(data_path="location",frame=frame)
    friend.location.z=0.05*math.sin(frame*0.12+1.2)
    friend.keyframe_insert(data_path="location",frame=frame)

scene.frame_set(1)
bpy.ops.render.render(animation=True)
