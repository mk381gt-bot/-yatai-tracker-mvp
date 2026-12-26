# ミーピーシアターのロゴ（レイトレーシング版）。使い方は README.md
# 引数: コマ番号 幅 高さ サンプル数 スレッド数 出力先
import bpy,os,sys,math,time
from math import pi,sin,cos,radians as R
from mathutils import Vector
a=sys.argv; frames=eval(a[1]); W,H,SPP,TH=map(int,a[2:6]); out=a[6]
FPS=24; N=144; import os; S=os.path.join(os.path.dirname(os.path.abspath(__file__)),'')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; C=sc.collection
def add(n,d): o=bpy.data.objects.new(n,d); C.objects.link(o); return o
def mat(n,col,metal=0,rough=.2,em=None,es=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
    if em: b.inputs['Emission Color'].default_value=(*em,1); b.inputs['Emission Strength'].default_value=es
    return m
gold=mat('gold',(1,.56,.13),1,.15); gold2=mat('gold2',(.85,.46,.12),1,.32)
lac=mat('lacquer',(.004,.008,.03),0,.12); floor=mat('floor',(.004,.006,.014),0,.09)
def curve(n,polys,ext,bev,m,parent=None,y=0):
    c=bpy.data.curves.new(n,'CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=ext; c.bevel_depth=bev; c.bevel_resolution=4
    for p in polys:
        s=c.splines.new('POLY'); s.points.add(len(p)-1); s.use_cyclic_u=True
        for q,(x,z) in zip(s.points,p): q.co=(x,z,0,1)
    o=add(n,c); c.materials.append(m); o.rotation_euler=(pi/2,0,0); o.location=(0,y,0); o.parent=parent; return o
def circ(r,cx=0,cy=0,n=320): return [(cx+r*cos(2*pi*i/n),cy+r*sin(2*pi*i/n)) for i in range(n)]
# emblem
E=add('emblem',None); E.location=(0,0,2.85)
reel=add('reel',None); reel.parent=E
hol=[circ(.125,1.06*cos(2*pi*i/10),1.06*sin(2*pi*i/10),48) for i in range(10)]
curve('ring',[circ(1.28),circ(.86)]+hol,.07,.03,gold,reel)
curve('disc',[circ(.88)],.03,.005,lac,E)
curve('inner',[circ(.84),circ(.79)],.07,.012,gold,E)
star=[((.15 if i%2==0 else .062)*cos(pi/2+i*pi/5),.50+(.15 if i%2==0 else .062)*sin(pi/2+i*pi/5)) for i in range(10)]
curve('star',[star],.06,.012,gold,E,-.065)
def text(n,s,font,size,z,ext,bev,m,parent=None,y=0,sp=1):
    t=bpy.data.curves.new(n,'FONT'); t.body=s; t.font=bpy.data.fonts.load(S+'fonts/'+font)
    t.size=size; t.align_x='CENTER'; t.align_y='CENTER'; t.extrude=ext; t.bevel_depth=bev; t.bevel_resolution=3; t.space_character=sp
    o=add(n,t); t.materials.append(m); o.rotation_euler=(pi/2,0,0); o.location=(0,y,z); o.parent=parent; return o
text('M','M','Cinzel_800ExtraBold_clean.ttf',1.0,-.13,.06,.014,gold,E,-.065)
B=add('back',None); B.parent=E; B.rotation_euler=(0,0,pi)
curve('star2',[star],.06,.012,gold,B,-.065); text('M2','M','Cinzel_800ExtraBold_clean.ttf',1.0,-.13,.06,.014,gold,B,-.065)
text('en','MIIPY THEATER','Cinzel_800ExtraBold_clean.ttf',.72,1.10,.07,.012,gold,sp=1.06)
text('jp','ミーピーシアター','ShipporiMincho_700Bold_clean.ttf',.38,.45,.025,.005,gold,sp=1.25)
for sx in(-1,1):
    x0,x1=2.0*sx,3.1*sx
    curve('ln',[[(x0,.44),(x1,.44),(x1,.462),(x0,.462)]],.01,.002,gold)
# floor
bpy.ops.mesh.primitive_plane_add(size=80); bpy.context.object.data.materials.append(floor)
# light beams: soft additive cones
def beam(x,y,ph,amp,base):
    import bmesh
    L=16; bm=bmesh.new(); n=64; ra,rb=.10,1.5
    v=[bm.verts.new(p) for p in((-ra,0,0),(ra,0,0),(rb,0,L),(-rb,0,L))]; bm.faces.new(v)
    me=bpy.data.meshes.new('beam'); bm.to_mesh(me); o=add('beam',me); o.location=(x,y,0)
    m=bpy.data.materials.new('beam'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); nd=t.nodes.new; lk=t.links.new
    o_=nd('ShaderNodeOutputMaterial'); ad=nd('ShaderNodeAddShader'); tr=nd('ShaderNodeBsdfTransparent'); em=nd('ShaderNodeEmission')
    em.inputs[0].default_value=(.55,.70,1,1)
    tc=nd('ShaderNodeTexCoord'); sp=nd('ShaderNodeSeparateXYZ'); lk(tc.outputs['Object'],sp.inputs[0])
    def M(op,a,b):
        q=nd('ShaderNodeMath'); q.operation=op
        for k,v_ in enumerate((a,b)):
            if isinstance(v_,(int,float)): q.inputs[k].default_value=v_
            else: lk(v_,q.inputs[k])
        return q.outputs[0]
    u=M('DIVIDE',sp.outputs[0],M('ADD',ra,M('MULTIPLY',sp.outputs[2],(rb-ra)/L)))
    pw=M('POWER',M('MAXIMUM',M('SUBTRACT',1,M('MULTIPLY',u,u)),0),1.6)
    mr=nd('ShaderNodeMapRange'); mr.inputs[2].default_value=L*.75; mr.inputs[3].default_value=1; mr.inputs[4].default_value=0; mr.interpolation_type='SMOOTHERSTEP'; lk(sp.outputs[2],mr.inputs[0])
    mu=nd('ShaderNodeMath'); mu.operation='MULTIPLY'; lk(pw,mu.inputs[0]); lk(mr.outputs[0],mu.inputs[1])
    m2=nd('ShaderNodeMath'); m2.operation='MULTIPLY'; m2.inputs[1].default_value=.19; lk(mu.outputs[0],m2.inputs[0])
    lk(m2.outputs[0],em.inputs[1]); lk(tr.outputs[0],ad.inputs[0]); lk(em.outputs[0],ad.inputs[1]); lk(ad.outputs[0],o_.inputs[0])
    me.materials.append(m); o.visible_shadow=False; o.visible_diffuse=False
    return o,ph,amp,base
beams=[beam(-5.2,6,0,7,20),beam(-2.4,7,1.7,6,-9),beam(2.4,7,3.4,6,9),beam(5.2,6,4.9,7,-20)]
# lights
def area(n,loc,tgt,sx,sy,p,col):
    l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=p; l.color=col
    o=add(n,l); o.location=loc; aim(o,tgt); o.visible_camera=False; return o
def aim(o,t): o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
area('key',(-5,-7,6.5),(0,0,1.8),2.5,2.5,330,(1,.86,.66))
area('fill',(6.5,-6,3),(0,0,1.6),1.2,5,120,(.55,.70,1))
area('top',(0,-1.5,7),(0,0,1.5),6,.8,160,(1,.9,.75))
area('rimL',(-7,4,7.5),(0,0,2),.8,4,300,(.6,.75,1)); area('rimR',(7,4,7.5),(0,0,2),.8,4,300,(1,.75,.45))
bpy.ops.mesh.primitive_plane_add(size=1); fr=bpy.context.object; fr.scale=(18,9,1); fr.location=(0,-15,4.5); fr.rotation_euler=(pi/2,0,0)
m=bpy.data.materials.new('front'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); nd=t.nodes.new; lk=t.links.new
tc=nd('ShaderNodeTexCoord'); sp=nd('ShaderNodeSeparateXYZ'); lk(tc.outputs['Generated'],sp.inputs[0])
ma=nd('ShaderNodeMath'); ma.operation='MULTIPLY_ADD'; ma.inputs[1].default_value=.22; lk(sp.outputs[0],ma.inputs[0]); lk(sp.outputs[1],ma.inputs[2])
cr=nd('ShaderNodeValToRGB'); el=cr.color_ramp.elements; cr.color_ramp.interpolation='EASE'
el[0].position=0; el[0].color=(.75,.75,.75,1); el[1].position=1; el[1].color=(.55,.55,.55,1)
for q,v in((.20,.9),(.42,.16),(.62,.22),(.84,.85)): e=el.new(q); e.color=(v,v,v,1)
lk(ma.outputs[0],cr.inputs[0]); em=nd('ShaderNodeEmission'); em.inputs[0].default_value=(1,.80,.45,1); lk(cr.outputs[0],em.inputs[1])
oo=nd('ShaderNodeOutputMaterial'); lk(em.outputs[0],oo.inputs[0]); fr.data.materials.append(m); fr.visible_camera=False
sweep=area('sweep',(0,-6,2),(0,0,1.8),.55,7,1,(1,.93,.8))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=next(x for x in w.node_tree.nodes if x.type=='BACKGROUND'); bg.inputs[0].default_value=(.010,.018,.050,1); bg.inputs[1].default_value=.5
cd=bpy.data.cameras.new('cam'); cam=add('cam',cd); sc.camera=cam; cd.lens=40
sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=SPP; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.02
cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.max_bounces=6; cy.diffuse_bounces=1; cy.glossy_bounces=4; cy.transparent_max_bounces=16; cy.sample_clamp_indirect=3; cy.sample_clamp_direct=5; cy.caustics_reflective=False
sc.render.use_persistent_data=True; sc.render.threads_mode='FIXED'; sc.render.threads=TH
sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
sc.render.image_settings.file_format='PNG'
ss=lambda x:(lambda x:x*x*x*(x*(6*x-15)+10))(max(0,min(1,x)))
import os
if os.environ.get('CROP'):
    r_=sc.render; r_.use_border=True; r_.use_crop_to_border=True; r_.border_min_x,r_.border_max_x,r_.border_min_y,r_.border_max_y=eval(os.environ['CROP'])
if os.environ.get('NOBEAM'):
    for b in beams: b[0].hide_render=True
if os.environ.get('NODN'): cy.use_denoising=False
def spin(t): return R(-720*(1-min(1,t/2.8))**2)
E.rotation_mode=reel.rotation_mode='XYZ'
for f in range(-1,N+1):
    E.rotation_euler=(0,0,spin(max(0,f/FPS))); E.keyframe_insert('rotation_euler',frame=f)
    reel.rotation_euler=(0,R(9*f/FPS),0); reel.keyframe_insert('rotation_euler',frame=f)
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=.5
for f in frames:
    sc.frame_set(f); t=f/FPS
    d=t-2.72; g=ss(d/.16) if d<.16 else math.exp(-((d-.16)/.42)**1.5)
    k_=1+3.0*(g if d>0 else 0); em.inputs[0].default_value=(k_,.80*k_,.45*k_,1)
    for o,ph,amp,base in beams: o.rotation_euler=(R(-4),R(base+amp*sin(t*.8+ph)),0)
    k=max(0,min(1,(t-3.3)/2.3)); sweep.location=(-5.5+11*k,-6.5,2.6); aim(sweep,(0,0,1.7)); sweep.data.energy=max(.01,480*sin(pi*k)**.7)
    c=ss(t/6); cam.location=(-.3+.3*c,-10.7+.5*c,1.75); aim(cam,(0,0,1.80))
    sc.render.filepath=f'{out}/{f:04d}.png'; t0=time.time(); bpy.ops.render.render(write_still=True); print('FR',f,round(time.time()-t0,1),flush=True)
