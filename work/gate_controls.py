"""Native guide to the actual controllers. Limits and local Z values are read from scene data."""
def controls(objects):
    for door in objects:
        if not door.name.endswith(' • sliding leaf'):continue
        name=door.name.removesuffix(' • sliding leaf')
        lead=objects.get(name+' • movable counterweight')
        control=lead or door
        stop=door.constraints['Sill and head stops']
        high=lead['Fully open (m)'] if lead else stop.max_z
        low=lead['Fully closed (m)'] if lead else stop.min_z
        yield name,door,control,stop,low,high
def instructions(scene):
    notes=[
    '门机　/　先另存文件，在大纲搜索下列完整对象名。',
    '选中控制物件，在 3D 视图按 G 再按 Z，或在 N 面板改位置 Z。',
    '下表是位置 Z 的绝对值，单位为米。配重向下，门板向上。请在表列区间内调节。',
    '打开的门要关到尽头，先输入全闭位置，检查后再给位置插入关键帧。',
    '']
    for name,door,control,stop,closed,opened in controls(scene.objects):
        kind='水闸' if 'sluice' in name.lower() else ('外门' if 'outer' in name or 'Expedition' in name else '内门')
        notes.append(kind+'   '+control.name)
        notes.append('        全闭 %.3f     全开 %.3f     初始 %.3f'%(closed,opened,control.location.z))
    return notes+['']

