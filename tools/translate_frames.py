#!/usr/bin/env python3
"""
将帧数据JSON中的英文术语翻译为中文（街霸6游戏术语）
"""

import json
import glob
import os
import re

FRAME_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frame_data")

# ===== Section name translations =====
SECTION_MAP = {
    "Normal Moves": "通常技",
    "Unique Attacks": "特殊技",
    "Special Moves": "必杀技",
    "Super Arts": "超必杀技",
    "Throws": "投技",
    "Common Moves": "通用动作",
}

# ===== Attack type translations =====
TYPE_MAP = {
    "High": "上段",
    "Mid": "中段",
    "Low": "下段",
    "Throw": "投技",
    "Projectile": "飞行道具",
    "High - Projectile": "上段·飞行道具",
    "Low - Projectile": "下段·飞行道具",
    "Mid - Projectile": "中段·飞行道具",
    "High - Mid-air Projectile": "上段·空中飞行道具",
    "High - Projectile / High - Mid-air Projectile": "上段·飞行道具/空中飞行道具",
}

# ===== Move name component translations =====
MOVE_PARTS = {
    "Standing": "站",
    "Crouching": "蹲",
    "Jumping": "跳",
    "Light Punch": "轻拳",
    "Medium Punch": "中拳",
    "Heavy Punch": "重拳",
    "Light Kick": "轻脚",
    "Medium Kick": "中脚",
    "Heavy Kick": "重脚",
    "Forward Dash": "前冲",
    "Backward Dash": "后退",
    "Forward Jump": "前跳",
    "Backward Jump": "后跳",
    "Neutral Jump": "垂直跳",
    "Drive Impact": "冲击（DI）",
    "Drive Parry": "格挡（DP）",
    "Drive Rush": "疾跑（DR）",
    "Drive Reversal": "逆转（Drive Reversal）",
    "Throw Escape": "拆投",
    "When near opponent": "近身时",
    "Shoulder Throw": "肩摔",
    "Somersault Throw": "翻摔",
}

# ===== Notes translation dictionary =====
NOTES_DICT = {
    # Core mechanics
    "Invincible": "无敌",
    "invincible": "无敌",
    "strikes": "打击",
    "throws": "投技",
    "projectiles": "飞行道具",
    "low attacks": "下段攻击",
    "mid-air attacks": "空中攻击",
    "mid-air projectiles": "空中飞行道具",
    "strikes with mid-air hitboxes": "具有空中判定的打击",
    "from frame": "从第",
    "to frame": "帧到第",
    "from frames": "从第",
    "between frames": "在第",
    "frame ": "帧",
    "frames": "帧",
    
    # Properties
    "Super Armor": "霸体",
    "super armor": "霸体",
    "Armor Break": "破甲",
    "armor break": "破甲",
    "overhead": "中段",
    "Overhead": "中段",
    "knockdown": "倒地",
    "Knockdown": "倒地",
    "slam knockdown": "叩地倒地",
    "wall splat": "贴墙",
    "wall bounce": "墙弹",
    "Wall Splat": "贴墙",
    "crumple": "崩溃",
    "Crumple": "崩溃",
    "juggle": "浮空追击",
    "Juggle": "浮空追击",
    "chip": "削血",
    "Chip": "削血",
    "guard break": "破防",
    "Guard Break": "破防",
    "counter": "反击",
    "Counter": "反击",
    "Punish Counter": "惩罚反击",
    "punish counter": "惩罚反击",
    "whiff": "落空",
    "Whiff": "落空",
    
    # Cancel types
    "Can be rapid canceled": "可以连打取消",
    "rapid canceled": "连打取消",
    "canceled into": "取消为",
    "canceled on": "取消于",
    "Cancel": "取消",
    "cancel": "取消",
    
    # Recovery
    "recovery": "硬直",
    "Recovery": "硬直",
    "recovery added": "额外硬直",
    "overall": "全体",
    
    # Drive system
    "Drive Gauge": "Drive槽",
    "Drive Parry": "Drive格挡",
    "Drive Rush": "Drive疾跑",
    "Drive Impact": "Drive冲击",
    "Drive Reversal": "Drive逆转",
    "Burnout": "燃尽",
    "burnout": "燃尽",
    "Super Art gauge": "超必杀槽",
    
    # States and conditions
    "on hit": "命中时",
    "on block": "防御时",
    "on whiff": "落空时",
    "Completely invincible": "完全无敌",
    "Minimum guaranteed damage": "最低保证伤害",
    "Properties change": "属性变化",
    "Values do not change": "数值不变",
    "the attack misses": "攻击落空",
    "the attack hits": "攻击命中",
    "the attack lands": "攻击命中",
    "mid-air opponent": "空中对手",
    "grounded opponent": "地面对手",
    "Produces a": "产生",
    "Holding the button": "长按按键",
    "continues the action": "延续动作",
    "close range": "近距离",
    "far range": "远距离",
    "Can transition to": "可转移至",
    "follow-up": "追加",
    "Follow-up": "追加",
    
    # Common phrases  
    "attack": "攻击",
    "active": "持续",
    "startup": "发生",
    "hit": "命中",
    "damage": "伤害",
    "Deals": "造成",
    "Gains": "获得",
    "hits": "段",
    "second": "第二段",
    "first": "第一段",
    "last": "最后一段",
    "only": "仅",
    "timer": "计时器",
    "consumed": "消耗",
    "increases": "增加",
    "becomes": "变为",
    "opponent": "对手",
}


def translate_type(type_str):
    """翻译攻击判定类型"""
    if not type_str:
        return type_str
    
    # Handle asterisk prefix (e.g. *Mid, *Low)
    prefix = ''
    t = type_str
    if t.startswith('*'):
        prefix = '*'
        t = t[1:]
    
    # Try exact match first
    if t in TYPE_MAP:
        return prefix + TYPE_MAP[t]
    
    # Handle compound types like "HighMid", "MidHigh", "LowLow"
    # Split camelCase compounds
    parts = re.findall(r'High|Mid|Low|Throw|Projectile', t)
    if parts and ''.join(parts) == t:
        translated = ''.join(TYPE_MAP.get(p, p) for p in parts)
        return prefix + translated
    
    return type_str


def translate_notes(notes):
    """翻译备注内容"""
    if not notes:
        return notes
    
    result = notes
    
    # Specific full-phrase replacements first
    full_phrases = [
        ("Can be rapid canceled", "可连打取消"),
        ("Completely invincible", "完全无敌"),
        ("Minimum guaranteed damage", "最低保证伤害"),
        ("Values do not change", "数值不变"),
        ("Properties change to the following when the attack lands as a Punish Counter", "惩罚反击命中时属性变为以下数值"),
        ("Properties change to the following when", "以下情况时属性变化："),
        ("the attack misses", "攻击落空时"),
        ("Can transition to", "可转移至"),
        ("Holding the button continues the action", "长按按键延续动作"),
        ("the attack hits a mid-air opponent", "攻击命中空中对手时"),
        ("when performed at close range", "近距离时"),
        ("follow-up attack", "追加攻击"),
        
        # Invincibility patterns
        ("Invincible to strikes and projectiles from frames", "打击·飞行道具无敌 第"),
        ("Invincible to strikes and projectiles from frame", "打击·飞行道具无敌 第"),
        ("Invincible to strikes and throws from frame", "打击·投技无敌 第"),
        ("Invincible to strikes and throws between frames", "打击·投技无敌 第"),
        ("Invincible to strikes and throws from frames", "打击·投技无敌 第"),
        ("Invincible to projectiles from frames", "飞行道具无敌 第"),
        ("Invincible to projectiles from frame", "飞行道具无敌 第"),
        ("Invincible to low attacks from frames", "下段无敌 第"),
        ("Invincible to mid-air attacks from frames", "空中攻击无敌 第"),
        ("Invincible against mid-air projectiles and strikes with mid-air hitboxes from frames", "空中飞行道具·空中判定打击无敌 第"),
        ("Invincible against mid-air projectiles and strikes with mid-air hitboxes from frame", "空中飞行道具·空中判定打击无敌 第"),
        ("Invincible against strikes and throws from frames", "打击·投技无敌 第"),
        ("Invincible against strikes from the knee and up from frames", "膝盖以上打击无敌 第"),
        ("Invincible from frame", "无敌 第"),
        
        # Frame references  
        ("to frame ", "帧~第"),
        (" to ", "~"),
        (" - ", "~"),
        
        # Drive system
        ("Super Armor for", "霸体承受"),
        ("Super Armor", "霸体"),
        ("Drive Gauge", "Drive槽"),
        ("Drive Parry", "Drive格挡"),
        ("Drive Rush", "Drive疾跑"),
        ("Drive Impact", "Drive冲击"),
        ("Drive Reversal", "Drive逆转"),
        ("Super Art gauge", "超必杀槽"),
        ("Burnout", "燃尽"),
        
        # Hit effects
        ("Produces a wall splat on hit", "命中时产生贴墙效果"),
        ("Produces a slam knockdown on hit", "命中时产生叩地倒地"),
        ("Produces a knockdown on hit", "命中时产生倒地"),
        ("wall splat", "贴墙"),
        ("wall bounce", "墙弹"),
        ("slam knockdown", "叩地倒地"),
        ("knockdown", "倒地"),
        ("crumple state", "崩溃状态"),
        ("Crumple state", "崩溃状态"),
        ("juggle state", "浮空状态"),
        ("Juggle state", "浮空状态"),
        
        # Counter
        ("Punish Counter", "惩罚反击"),
        ("Counter", "反击"),
        
        # Recovery/frames
        ("frames of recovery added when", "帧额外硬直，当"),
        ("frames of recovery", "帧硬直"),
        ("active frame", "持续帧"),
        ("frame ", "帧"),
        ("frames", "帧"),
        
        # Misc
        ("overhead", "中段"),
        ("on hit", "命中时"),
        ("on block", "防御时"),
        ("chip damage", "削血伤害"),
        ("Armor Break", "破甲"),
        ("armor break", "破甲"),
        ("cancel", "取消"),
        ("Cancel", "取消"),
        ("canceled", "取消"),
        ("Deals", "造成"),
        ("Gains", "获得"),
        ("damage", "伤害"),
        ("opponent", "对手"),
        ("attack", "攻击"),
        ("hits", "段"),
    ]
    
    for en, zh in full_phrases:
        result = result.replace(en, zh)
    
    return result


def translate_section_name(name):
    """翻译分类名"""
    return SECTION_MAP.get(name, name)


def translate_move_name(name):
    """翻译招式名称 - 保留专有名词，翻译通用部分"""
    result = name
    
    # Common move components
    replacements = [
        ("Standing Light Punch", "站轻拳"),
        ("Standing Medium Punch", "站中拳"),
        ("Standing Heavy Punch", "站重拳"),
        ("Standing Light Kick", "站轻脚"),
        ("Standing Medium Kick", "站中脚"),
        ("Standing Heavy Kick", "站重脚"),
        ("Crouching Light Punch", "蹲轻拳"),
        ("Crouching Medium Punch", "蹲中拳"),
        ("Crouching Heavy Punch", "蹲重拳"),
        ("Crouching Light Kick", "蹲轻脚"),
        ("Crouching Medium Kick", "蹲中脚"),
        ("Crouching Heavy Kick", "蹲重脚"),
        ("Jumping Light Punch", "跳轻拳"),
        ("Jumping Medium Punch", "跳中拳"),
        ("Jumping Heavy Punch", "跳重拳"),
        ("Jumping Light Kick", "跳轻脚"),
        ("Jumping Medium Kick", "跳中脚"),
        ("Jumping Heavy Kick", "跳重脚"),
        ("Forward Dash", "前冲"),
        ("Backward Dash", "后退"),
        ("Forward Jump", "前跳"),
        ("Backward Jump", "后跳"),
        ("Neutral Jump", "垂直跳"),
        ("Forward Throw", "前投"),
        ("Back Throw", "后投"),
        ("(When near opponent)", "（近身时）"),
        ("Drive Impact", "Drive冲击"),
        ("Drive Parry", "Drive格挡"),
        ("Drive Rush", "Drive疾跑"),
        ("Drive Reversal", "Drive逆转"),
        ("Throw Escape", "拆投"),
        ("Throw Tech", "拆投"),
    ]
    
    for en, zh in replacements:
        result = result.replace(en, zh)
    
    return result


def translate_file(filepath):
    """翻译单个帧数据JSON文件"""
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    for section in data.get('sections', []):
        section['name'] = translate_section_name(section['name'])
        for row in section.get('rows', []):
            row['name'] = translate_move_name(row.get('name', ''))
            row['type'] = translate_type(row.get('type', ''))
            row['notes'] = translate_notes(row.get('notes', ''))
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    files = glob.glob(os.path.join(FRAME_DIR, "*.json"))
    print(f"找到 {len(files)} 个帧数据文件")
    
    for filepath in sorted(files):
        name = os.path.splitext(os.path.basename(filepath))[0]
        translate_file(filepath)
        print(f"  ✅ {name}")
    
    print(f"\n翻译完成！共处理 {len(files)} 个文件")


if __name__ == '__main__':
    main()
