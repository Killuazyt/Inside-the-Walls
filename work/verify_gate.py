"""Test the local actuators without running any embedded code."""
from pathlib import Path
import bpy,sys,os,json
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'vendor')]
from gate_controls import controls,instructions
notes='在大纲搜索 sliding leaf。门板仅开放垂直方向。G 后按 Z 可调整高度，\n硬限位、提升绳与平衡重已有约束。如需开关城门，可直接移动对应门板。\n'
def spot(s):
    objects=s.objects
    rows=[]
    for name,d,c,stop,closed,opened in controls(objects):
        door=d
        lock=c!=d
        assert tuple(c.lock_location)==(True,True,False)
        assert tuple(d.lock_location)==(True,True,lock)
        assert not c.hide_select and c.parent is None
        orig=float(c.location.z)
        assert closed>opened if lock else opened>closed
        water='sluice' in name.lower()
        rp=objects[name+' • lifting ropes']
        pair=objects.get(name+' • paired counterweight')
        stone=objects.get(name+' • travelling stone')
        line=objects.get(name+' • gallery ropes')
        under=objects.get(name+' • return ropes')
        heights=[]
        deps=bpy.context.evaluated_depsgraph_get()
        def z(o):
            return float(o.evaluated_get(deps).matrix_world.translation.z)
        def end(o):
            return float((o.evaluated_get(deps).matrix_world@Vector((0,0,-1))).z)
        try:
            for u in (0.,.125,.25,.375,.5,.625,.75,.875,1.):
                c.location.z=closed+(opened-closed)*u
                bpy.context.view_layer.update()
                heights.append(z(d))
                assert abs(z(d)-(stop.min_z+(stop.max_z-stop.min_z)*u))<.00005,(name,z(d),u,stop.min_z,stop.max_z)
                assert abs(end(rp)-z(d)-(15.35 if water else 13.92)-.357)<.0001,(name,u)
                if stone:
                    assert abs(z(stone)-(24.482 if water else 21.243)-stop.max_z+z(d))<.00007
                    assert abs(end(line)-z(stone)-2.806)<.0001
                if pair:
                    assert abs(z(pair)-z(c))<.00003
                    assert abs(end(under)-z(c)-1.486)<.0001
        finally:
            c.location.z=orig
            bpy.context.view_layer.update()
        assert all(a<b for a,b in zip(heights,heights[1:]))
        assert abs(z(c)-orig)<.00003
        typ='水闸' if water else '外门' if ('outer' in name or 'Expedition' in name) else '内门'
        row=[typ,c.name,round(closed,3),round(opened,3),round(orig,3)]
        rows.append(row)
        print('Z checked',row,flush=True)
    assert len(rows)==3
    return rows
def readback(sc):
    key=Path(bpy.data.filepath).stem
    page=next(t for t in bpy.data.texts if t.name.startswith('00'))
    assert '门机　/　' in page.as_string() and not notes in page.as_string()
    assert '\n'.join(instructions(sc)) in page.as_string()
    rows=spot(sc)
    assert sorted(rows)==sorted(json.loads((ROOT/'actuators.json').read_text())[key])
    print('CONFIRMED',key,'27 actuations')
