#!/usr/bin/env python3
"""
第二轮翻译 - 修复第一轮残留的英文碎片并补充更多翻译
招式专有名词（如 Hadoken, Serenity Stream 等）保留英文原名
"""

import json
import glob
import os
import re

FRAME_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frame_data")


def translate_notes_pass2(text):
    if not text:
        return text

    s = text

    # ===== 修复第一轮的断词残留 =====
    # "取消ed" → "取消"
    s = s.replace("取消ed", "取消")
    # "攻击 段" should be "攻击命中" in context
    s = s.replace("攻击落空时", "攻击落空时")

    # ===== 全句/长句翻译（优先匹配） =====
    long_phrases = [
        # Classic / Modern controls
        ("With Classic Controls", "经典操作时"),
        ("With Modern Controls", "摩登操作时"),
        ("Classic controls", "经典操作"),
        ("Modern controls", "摩登操作"),

        # Screen freeze / Perfect Parry
        ("No screen freeze occurs", "不产生画面停顿"),
        ("Screen freeze occurs until the", "画面停顿直到"),
        ("The player on the receiving end of a Perfect Parry cannot", "被完美格挡的一方无法"),
        ("Perfect Parry activates when an", "完美格挡在以下情况触发："),
        ("Perfect Parry", "完美格挡"),
        ("added on Perfect Parry", "完美格挡时追加"),

        # Parry
        ("Parry hitbox is extended for as long as the buttons are held", "按住按键时格挡判定延长"),
        ("Only blocks can be performed during the recovery period", "硬直期间只能防御"),
        ("a parry is input", "输入格挡"),

        # Considered airborne
        ("Considered airborne from", "从第"),
        ("Considered airborn from", "从第"),
        ("Considered airborne after", "之后视为空中状态 第"),
        ("Considered airborne on", "视为空中状态 第"),
        ("Is considered airborne from", "从第"),

        # Forces effects
        ("Forces a Hard Knockdown on", "产生硬倒地于"),
        ("Forces a Hard Knockdown", "产生硬倒地"),
        ("forces a Hard Knockdown", "产生硬倒地"),
        ("Hard Knockdown", "硬倒地"),
        ("Forces a spinning", "产生旋转"),
        ("Forces a hard", "产生硬"),
        ("Forces a blowback", "产生吹飞"),
        ("forces the", "迫使"),
        ("Forces the", "迫使"),
        ("Forces a ground bound if", "产生地面弹起，如果"),
        ("Forces a", "产生"),

        # Produces effects
        ("Produces a Hard Knockdown", "产生硬倒地"),
        ("Produces a floor bounce only when the falling", "仅在下落时产生地面弹起"),
        ("Produces a ground bound during a mid-air hit", "空中命中时产生地面弹起"),
        ("Produces a ground bound on the final", "最终段产生地面弹起"),
        ("Produces a ground bound on", "产生地面弹起于"),
        ("Produces a ground bound when hitting a mid-air", "命中空中对手时产生地面弹起"),
        ("Produces a blowback", "产生吹飞"),
        ("Produces a crumple stun for", "产生崩溃硬直，持续"),
        ("Produces a crumple stun if the", "产生崩溃硬直，如果"),
        ("Produces a crumple stun on", "产生崩溃硬直于"),
        ("Produces a crumple stun", "产生崩溃硬直"),
        ("Produces a hard", "产生硬"),
        ("Produces a", "产生"),

        # Invincibility (补充)
        ("Fully invincible from", "完全无敌 第"),
        ("Fully invincible for", "完全无敌 持续"),
        ("Invincible against projectiles from", "飞行道具无敌 第"),
        ("Projectile invincibility from", "飞行道具无敌 第"),
        ("Projectile invincible from", "飞行道具无敌 第"),
        ("Throw invincible from", "投技无敌 第"),
        ("invincibility from", "无敌 第"),
        ("invincibility not granted if you continue the parry", "持续格挡时不给予无敌"),
        ("Invincible", "无敌"),
        ("invincible between", "无敌 第"),
        ("invincible from", "无敌 第"),

        # Body invincibility
        ("Bottom half of the body is projectile invincible from", "下半身飞行道具无敌 第"),
        ("Lower body is invincible", "下半身无敌"),
        ("Upper body has", "上半身拥有"),
        ("Feet are invincible between", "脚部无敌 第"),
        ("Feet are", "脚部"),
        ("full body armor properties", "全身霸体属性"),

        # Cancels (修复ed残留)
        ("Can be 取消", "可以取消"),
        ("Can only be 取消", "只能取消"),
        ("can be 取消", "可以取消"),
        ("The last hit can be 取消", "最后一段可以取消"),
        ("The final hit can be 取消", "最终段可以取消"),
        ("Only the first hit can be 取消", "只有第一段可以取消"),
        ("Only the second hit can be 取消", "只有第二段可以取消"),
        ("Only the last hit can be 取消", "只有最后一段可以取消"),
        ("Only the final", "只有最终"),
        ("Only the non-cinematic version can be 取消", "只有非过场版本可以取消"),
        ("Only the second", "只有第二段"),
        ("Only the first", "只有第一段"),
        ("Only the", "只有"),

        # Transition / Cancel into
        ("Can transition into", "可转移至"),
        ("Can only transition into", "只能转移至"),
        ("Can only transition", "只能转移"),
        ("Can go into any transition", "可进入任意转移"),
        ("Can only go into the following", "只能进入以下"),
        ("Transitions into", "转移至"),
        ("Transitions even when", "即使在"),
        ("Transition into feint by holding the button", "按住按键转移至虚招"),
        ("Only transitions", "只能转移"),
        ("Will only transition into the", "只会进入"),
        ("Will only transition", "只会转移"),

        # into specific actions (ed into X → 为X)
        ("into a standing position", "为站立状态"),
        ("into a special move or Super Art from", "为必杀技或超必杀技 从第"),
        ("into a special move or Super Art on the", "为必杀技或超必杀技于第"),
        ("into a special move or Super Art on", "为必杀技或超必杀技于"),
        ("into a special move or Super Art", "为必杀技或超必杀技"),
        ("into a special move between", "为必杀技 第"),
        ("into a special move from", "为必杀技 从第"),
        ("into a special move", "为必杀技"),
        ("into any Super Art", "为任意超必杀技"),
        ("into a Super Art", "为超必杀技"),
        ("into Super Art", "为超必杀技"),
        ("into a jump if the", "为跳跃，如果"),
        ("into a jump", "为跳跃"),
        ("into a forward dash between", "为前冲 第"),
        ("into a mid-air", "为空中"),
        ("into a normal jumping", "为普通跳跃"),
        ("into a Level", "为Level"),
        ("into Level", "为Level"),
        ("into any branching", "为任意分支"),
        ("into any offshoot", "为任意派生"),
        ("into branching moves from", "为分支招式 从第"),
        ("into actions other than a parry from the", "为格挡以外的动作 从第"),
        ("into any special-canceable normal or unique", "为任意可取消的通常技或特殊技"),
        ("into anything except walk", "为行走以外的任何动作"),
        ("into an", "为"),
        ("into any", "为任意"),
        ("into", "为"),

        # 命中/防御
        ("on hit", "命中时"),
        ("On hit", "命中时"),
        ("on block", "防御时"),
        ("is blocked or misses", "被防御或落空时"),
        ("is blocked", "被防御时"),
        ("blocked", "被防御"),
        ("on whiff", "落空时"),
        ("misses", "落空"),

        # Properties change
        ("Properties change and", "属性变化并且"),
        ("Properties change", "属性变化"),
        ("change its properties", "改变属性"),
        ("change properties", "改变属性"),
        ("change the properties of this move", "改变此招式属性"),
        ("change the transition", "改变转移"),
        ("change the", "改变"),
        ("Changes the properties of", "改变以下招式的属性："),
        ("Changes", "变化"),

        # Values / Damage
        ("Values after the backslash represent", "反斜杠后的数值表示"),
        ("Values in parentheses represent", "括号内数值表示"),
        ("Values represent when the", "数值表示当"),
        ("Values represent if", "数值表示"),
        ("Values do not change", "数值不变"),
        ("Frame data displays the shortest distance", "帧数据显示最短距离"),
        ("Minimum guaranteed 伤害", "最低保证伤害"),
        ("Damage changed", "伤害变化"),
        ("Damage changes", "伤害变化"),
        ("Damage increases in line with Drink level", "伤害随Drink等级提升"),
        ("Damage increases the higher the Medal level", "伤害随Medal等级提高"),
        ("Damage is increased", "伤害增加"),
        ("Damage is", "伤害为"),
        ("Damage set", "伤害设定"),
        ("Damage when hitting a mid-air", "命中空中对手时的伤害"),
        ("individual 伤害", "独立伤害"),
        ("Does not hit crouching", "不命中蹲下"),
        ("Does not hit against moves invincible", "不命中无敌招式"),
        ("Does not hit the", "不命中"),
        ("Does not hit an", "不命中"),
        ("Does not hit", "不命中"),
        ("Does not go into full cinematic animation", "不进入完整过场动画"),
        ("Does not have additional combo scaling if the", "无额外连段补正，如果"),
        ("Does", "造成"),

        # Combo scaling
        ("Combo scaling added", "追加连段补正"),
        ("Combo scaling occurs after the", "连段补正从第"),
        ("Combo scaling starts from the", "连段补正从第"),
        ("combo scaling is", "连段补正为"),
        ("Immediate Scaling added when", "立即追加补正，当"),
        ("Initial scaling of", "初始补正"),
        ("Adds immediate scaling of", "追加立即补正"),
        ("is scaled", "被补正"),
        ("figure above is after it has already been scaled", "以上数值为补正后"),

        # Adds
        ("Adds a Drink level on", "命中时增加Drink等级"),
        ("Adds one Drink level on", "命中时增加一级Drink等级"),
        ("Adds a ground bounding effect during a mid-air hit", "空中命中时增加地面弹起效果"),
        ("Adds a ground bounding effect on", "增加地面弹起效果于"),
        ("Adds a timer set", "增加计时器"),
        ("Adds a Shuriken Bomb stock on", "命中时增加手里剑炸弹存量"),
        ("adds a Windclad stock on", "命中时增加风之衣存量"),
        ("Adds", "增加"),
        ("adds", "增加"),

        # Recovery
        ("Recovery added by", "追加硬直"),
        ("Recovery changes depending on the height of the", "硬直根据高度变化"),
        ("Recovery changes depending strength of the", "硬直根据强度变化"),
        ("Recovery increased by", "硬直增加"),
        ("Recovery is reduced by", "硬直减少"),
        ("Recovery reduced by", "硬直减少"),
        ("recovery added", "额外硬直"),
        ("Landing recovery can be", "着地硬直可以"),

        # Button / Hold
        ("Holding the button continues the action", "按住按键延续动作"),
        ("Hold and release the button for", "按住并释放按键"),
        ("Hold the button for over", "按住按键超过"),
        ("Hold the button for more than", "按住按键超过"),
        ("Hold the button for", "按住按键"),
        ("Hold down the button during the technique", "技能期间按住按键"),
        ("Hold down the button during startup", "发生期间按住按键"),
        ("Hold down the button for over", "按住按键超过"),
        ("Hold down the button", "按住按键"),
        ("Hold down on the stick during the move", "招式期间按住摇杆"),
        ("hold Down", "按住下"),
        ("hold version extends this window until", "按住版本延长窗口至"),
        ("If the button is held", "如果按住按键"),
        ("When the button is held", "按住按键时"),
        ("the button is released by", "按键在第"),
        ("if the button is released in the fastest situation", "以最快时机释放按键时"),
        ("by releasing the button between", "在第"),
        ("by holding the button for", "按住按键"),
        ("the held button version will be performed automatically", "将自动执行按住版本"),
        ("Pressing a direction on", "在第"),
        ("Press left or right during the", "期间按左或右"),
        ("Press left or right", "按左或右"),
        ("input the same command again", "再次输入相同指令"),

        # Drink level
        ("If Drink level is already at", "如果Drink等级已达到"),
        ("If this move is performed when the player is already at Drink level", "如果施放此招时玩家已达到Drink等级"),
        ("Temporarily raises Drink level", "临时提升Drink等级"),
        ("Drink Level", "Drink等级"),
        ("Drink level at", "Drink等级"),
        ("Drink level", "Drink等级"),
        ("raise drink level by", "提升Drink等级"),

        # Medal level
        ("Medal level increases by a single level", "Medal等级提升一级"),
        ("Medal Level", "Medal等级"),
        ("Medal level", "Medal等级"),
        ("increase depends on Medal level", "增量取决于Medal等级"),

        # Fuha / Stock
        ("when Fuha is stocked", "有风破存量时"),
        ("Fuha stock on", "风破存量"),
        ("stock on", "存量"),
        ("Stocks Sumo Spirit on", "命中时蓄积相扑魂"),
        ("if Sumo Spirit is active", "在相扑魂激活时"),

        # Denjin
        ("Denjin Charge stock added on the", "电刃蓄力存量增加于"),
        ("Denjin Charge stock can be held at a time", "同时可持有电刃蓄力存量"),
        ("Denjin Charge", "电刃蓄力"),

        # Windclad
        ("Windclad Stock", "风之衣存量"),

        # Super Art
        ("Super Art gauge", "超必杀槽"),
        ("Super Art or Critical Art", "超必杀技或Critical Art"),
        ("Super Art is active", "超必杀技激活时"),
        ("Critical Art", "Critical Art"),
        ("Super Art", "超必杀技"),
        ("Performed when there's not enough Super Gauge meter", "超必杀槽不足时施放"),

        # Drive system (补充)
        ("Reduces Drive", "减少Drive"),
        ("Increases the Drive", "增加Drive"),
        ("Recovers the Drive", "恢复Drive"),
        ("Consumes", "消耗"),
        ("consumed", "消耗"),
        ("Drive", "Drive"),

        # Poison
        ("Opponent enters poisoned state on contact with poison pool", "对手接触毒池后进入中毒状态"),
        ("Poison pool remains in place for", "毒池持续"),
        ("in a poisoned state", "在中毒状态下"),
        ("is already in a poisoned state", "已处于中毒状态"),

        # Wall
        ("connect with the stage wall", "接触场地墙壁"),
        ("Wall splat effect added on", "贴墙效果追加于"),
        ("Blowback time increased when hitting from close range", "近距离命中时吹飞时间增加"),
        ("Blowback", "吹飞"),

        # Active / Startup
        ("Active vaccuum hitbox", "有效真空判定"),
        ("active from", "生效 从第"),
        ("Start up changes depending on the distance from the", "发生帧根据距离变化"),
        ("Start up value is upon being activated", "发生帧为激活时的数值"),
        ("Start up value listed is when the", "列出的发生帧为"),
        ("Start up is", "发生帧为"),
        ("Start up", "发生帧"),

        # Clashes
        ("Clashes with projectiles", "与飞行道具相消"),
        ("Detonates a Psycho Mine", "引爆Psycho Mine"),
        ("Implants a Psycho Mine into the", "在对手身上植入Psycho Mine"),

        # Air currents (Rashid specific)
        ("An air current is generated during the", "期间产生气流"),
        ("Can be affected by air currents from", "可被气流影响 从第"),
        ("Attack properties changed by air currents are active from", "气流改变的攻击属性从第"),
        ("an air current that lasts", "产生持续的气流"),
        ("air currents", "气流"),

        # Movement
        ("Walk speed increased", "移动速度增加"),
        ("Movement can be stoppped from", "可以从第"),
        ("Can halt movement from", "可以从第"),
        ("Travel distance changes depending on the distance from the", "移动距离根据与对手的距离变化"),
        ("dashes", "冲刺"),

        # Generic phrases
        ("After technique is finished", "技能结束后"),
        ("After the", "之后"),
        ("from the", "从"),
        ("from close range", "近距离"),
        ("from mid-air normal", "从空中通常技"),
        ("from", "从"),
        ("when performed at close range", "近距离施放时"),
        ("When performed at close range", "近距离施放时"),
        ("When activated from close range", "近距离激活时"),
        ("When activated from furthest possible range", "最远距离激活时"),
        ("at close range", "近距离"),
        ("continue the technique for", "延续技能"),
        ("continue that", "继续"),
        ("continue", "继续"),
        ("extend the technique", "延长技能"),
        ("Timer is active for", "计时器持续"),
        ("either a branching", "分支"),
        ("a branching", "分支"),
        ("branching", "分支"),
        ("follow-up 攻击", "追加攻击"),
        ("follow-up", "追加"),
        ("Follow-up", "追加"),

        # "ed" artifacts from first pass
        ("ed by a jump", "为跳跃"),
        ("ed by a special move or 超必杀技 when the", "为必杀技或超必杀技，当"),
        ("ed by any normal or unique", "为任意通常技或特殊技"),
        ("ed by anything except walk", "为行走以外的任何动作"),
        ("ed by level", "等级提升"),
        ("ed by Level", "等级提升"),
        ("ed by", ""),
        ("ed on the", "于第"),
        ("ed until the", "直到"),
        ("ed up until the", "直到"),
        ("ed Forces a", "产生"),
        ("ed Only transitions", "只能转移"),
        ("ed from the", "从"),
        ("ed from", "从"),
        ("ed on", "于"),
        (" ed ", " "),

        # Cross-up
        ("Has cross-up", "拥有交叉判定"),
        ("as a cross-up", "作为交叉攻击"),
        ("cross-up", "交叉"),

        # Misc
        ("mid-air 对手", "空中对手"),
        ("mid-air combo", "空中连段"),
        ("mid-air special move", "空中必杀技"),
        ("mid-air normal", "空中通常技"),
        ("mid-air", "空中"),
        ("grounded 对手", "地面对手"),
        ("grounded", "地面"),
        ("airborne", "空中状态"),
        ("crouch", "蹲下"),
        ("crouching", "蹲下的"),
        ("standing", "站立"),
        ("打击命中时", "命中时"),

        ("second", "第二段"),
        ("Second", "第二段"),
        ("first", "第一段"),
        ("First", "第一段"),
        ("final", "最终"),
        ("last", "最后一段"),

        ("are added if", "追加，如果"),
        ("of 帧advantage", "帧有利"),
        ("advantage", "有利"),
        ("Overall", "全体"),
        ("overall", "全体"),
        ("extra", "额外"),
        ("total", "合计"),
        ("Total becomes", "合计变为"),
        ("only", "仅"),
        ("Only", "仅"),

        ("Recoverable", "可恢复"),
        ("Recovers", "恢复"),
        ("increased", "增加"),
        ("Increase", "增加"),
        ("increase", "增加"),
        ("increases", "增加"),
        ("decreased by", "减少"),
        ("Decreases the", "减少"),
        ("reduced by", "减少"),

        ("During the crouch", "蹲下期间"),
        ("During the", "期间"),
        ("During", "期间"),
        ("during movement", "移动期间"),
        ("during a 完美格挡", "完美格挡期间"),
        ("during a", "期间"),
        ("during this time", "此期间"),
        ("during", "期间"),

        ("While the", "当"),
        ("When a strike-based", "当打击类"),
        ("When the", "当"),
        ("when", "当"),

        ("If the", "如果"),
        ("if the", "如果"),
        ("if it", "如果"),
        ("if no direction is inputted the result will be a regular parry with an additional Drive increase of", "无方向输入时为普通格挡，额外增加Drive"),

        ("On the first frame", "第1帧"),
        ("Once", "一旦"),
        ("between", "第"),
        ("after it", "之后"),
        ("after landing on the ground", "着地后"),
        ("after the", "之后"),
        ("after this", "之后"),
        ("after", "之后"),
        ("before", "之前"),

        ("The 第二段 hit and subsequent", "第二段及后续"),

        ("can be", "可以"),
        ("Can be", "可以"),
        ("cannot", "不能"),
        ("Cannot", "不能"),
        ("Can", "可以"),

        ("Not", "不"),
        ("not", "不"),
        ("Also", "同时"),
        ("also", "同时"),
        ("even", "即使"),
        ("but", "但是"),
        ("and", "并且"),
        ("or", "或"),
        ("on the", "于"),
        ("on", "于"),
        ("for a", "为"),
        ("for", "持续"),
        ("in the air", "在空中"),
        ("in", "在"),
        ("the", ""),
        ("The", ""),
        ("is", ""),
        ("has", "拥有"),
        ("Has", "拥有"),
        ("are", ""),
        ("with", "使用"),
        ("from", "从"),
        ("to", "至"),
        ("of", "的"),
        ("this", "此"),
        ("that", "该"),
        ("a ", ""),
        ("an ", ""),
        ("its ", ""),
    ]

    for en, zh in long_phrases:
        s = s.replace(en, zh)

    # Clean up repeated spaces
    s = re.sub(r'  +', ' ', s)
    s = s.strip()

    return s


def translate_move_name_pass2(name):
    """第二轮招式名翻译 - 补充漏网的"""
    result = name
    
    more = [
        ("Neutral Jump", "垂直跳"),
        ("Forward Jump", "前跳"),
        ("Backward Jump", "后跳"),
        ("Forward Throw", "前投"),
        ("Back Throw", "后投"),
        ("High Jump", "大跳"),
        ("Drive Parry Cancel", "Drive格挡取消"),
        ("Throw 取消", "拆投"),
    ]
    
    for en, zh in more:
        result = result.replace(en, zh)
    
    return result


def process_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    for section in data.get('sections', []):
        for row in section.get('rows', []):
            row['name'] = translate_move_name_pass2(row.get('name', ''))
            row['notes'] = translate_notes_pass2(row.get('notes', ''))

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    files = glob.glob(os.path.join(FRAME_DIR, "*.json"))
    print(f"第二轮翻译 - 找到 {len(files)} 个文件")

    for filepath in sorted(files):
        name = os.path.splitext(os.path.basename(filepath))[0]
        process_file(filepath)
        print(f"  ✅ {name}")

    print(f"\n第二轮翻译完成！")
    
    # 统计残留英文
    remaining = 0
    for filepath in sorted(files):
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for section in data.get('sections', []):
            for row in section.get('rows', []):
                n = row.get('notes', '')
                if n and any(c.isascii() and c.isalpha() for c in n):
                    remaining += 1
    print(f"残留含英文的备注: {remaining} 条")


if __name__ == '__main__':
    main()
