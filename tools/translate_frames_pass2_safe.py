#!/usr/bin/env python3
"""
第二轮补充翻译 - 处理第一轮翻译后残留的英文结构短语
仅使用safe替换（完整短语或word-boundary正则）
"""

import json
import glob
import os
import re

FRAME_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frame_data")


def safe_replace_notes(text):
    if not text:
        return text
    s = text

    # === 阶段1: 长句完整替换 ===
    long_pairs = [
        # 通用结构
        ("Can be canceled with", "可取消为"),
        ("Can be canceled into", "可取消为"),
        ("Can be canceled from", "可从"),
        ("Can be canceled on frame", "可于第"),
        ("Can be canceled on", "可取消于"),
        ("Can only be canceled into", "只能取消为"),
        ("Can only be canceled on the 1st active frame if the attack hits", "只能在第1持续帧命中时取消"),
        ("Can only be canceled on", "只能取消于"),
        ("Can only be canceled", "只能取消"),
        ("Can be canceled", "可取消"),
        ("The last hit can be canceled", "最后一段可取消"),
        ("The final hit can be canceled", "最终段可取消"),
        ("Only the first hit can be canceled", "只有第1段可取消"),
        ("Only the last hit can be canceled", "只有最后一段可取消"),
        ("Only the non-cinematic version can be canceled", "只有非过场版本可取消"),
        ("Can be held", "可按住"),

        # Forces a + 效果
        ("Forces a spinning knockdown when hitting a mid-air opponent", "命中空中对手时产生旋转倒地"),
        ("Forces a spinning knockdown", "产生旋转倒地"),
        ("Forces a slam knockdown on counter or Punish Counter", "反击或惩罚反击时产生叩地倒地"),
        ("Forces a slam knockdown when hitting a mid-air opponent", "命中空中对手时产生叩地倒地"),
        ("Forces a slam knockdown", "产生叩地倒地"),
        ("Forces a juggle state when hitting a mid-air opponent", "命中空中对手时产生浮空状态"),
        ("Forces a juggle state", "产生浮空状态"),
        ("Forces a crumple stun", "产生崩溃硬直"),
        ("Forces a ground bound", "产生地面弹起"),
        ("Forces a hard knockdown", "产生硬倒地"),
        ("Forces a blowback", "产生吹飞"),
        ("Forces a wall bounce", "产生墙弹"),
        ("Forces the opponent into a standing position", "迫使对手站立"),

        # Recoverable
        ("Recoverable damage", "可恢复伤害"),
        ("Recoverable 伤害", "可恢复伤害"),

        # minimum guaranteed
        ("The minimum guaranteed damage is", "最低保证伤害为"),
        ("The minimum guaranteed 伤害 is", "最低保证伤害为"),
        ("minimum guaranteed damage", "最低保证伤害"),

        # Values/Properties
        ("Values do not change when the attack hits as a counter or Punish Counter", 
         "反击或惩罚反击命中时数值不变"),
        ("Values do not change when 攻击命中时 反击时 or 惩罚反击", 
         "反击或惩罚反击命中时数值不变"),
        ("Values do not change", "数值不变"),
        ("Properties change to the following when", "以下情况时属性变为："),

        # Always in
        ("Always in Punish Counter state during execution", "施放期间始终处于惩罚反击状态"),
        ("Always in 惩罚反击 state during execution", "施放期间始终处于惩罚反击状态"),

        # Available at
        ("Available at Drink Level", "要求Drink等级"),
        ("Available at Drive Level", "要求Drive等级"),

        # Deals
        ("Deals", "造成"),
        ("deals only", "仅造成"),
        ("deals", "造成"),

        # After
        ("After the", "在"),
        ("after the", "在"),

        # Changes to Level
        ("Changes to Level", "变化为Level"),

        # Classic/Modern
        ("Classic controls:", "经典操作:"),
        ("Modern controls:", "摩登操作:"),

        # The player...
        ("The player on the receiving end of a 完美格挡 cannot 取消 and is forced into a 惩罚反击 state until their move is finished",
         "被完美格挡的一方无法取消，且处于惩罚反击状态直到招式结束"),

        # Puts the opponent
        ("Puts the opponent in a", "使对手进入"),

        # this move
        ("this move", "此招"),

        # Transition phrases
        ("Can transition into feint on frame", "可转移至虚招 第"),
        ("Can transition into", "可转移至"),
        ("Can only transition into", "只能转移至"),
        ("Transitions into", "转移至"),
        ("Only transitions into the final hit if the first attack hits", "只有第1段命中时才转移至最终段"),
        ("Only transitions", "只能转移"),
        ("Will only transition into the 2nd attack if the first attack hits", "只有第1段命中时才转移至第2段攻击"),
        ("Will only transition into", "只会转移至"),

        # Does not
        ("Does not go into full cinematic animation", "不进入完整过场动画"),
        ("Does not hit crouching opponents", "不命中蹲下对手"),
        ("Does not hit an airborne opponent", "不命中空中对手"),
        ("Does not hit the opponent", "不命中对手"),
        ("Does not hit against", "不命中"),
        ("Does not hit", "不命中"),

        # Produces a... (补充)
        ("Produces a floor bounce", "产生地面弹起"),
        ("Produces a ground bound", "产生地面弹起"),
        ("Produces a wall bounce", "产生墙弹"),

        # on hit/block
        ("if the attack hits", "如果攻击命中"),
        ("when hitting a mid-air opponent", "命中空中对手时"),
        ("when hitting a", "命中时"),
        ("when the attack lands as a", "当攻击以"),
        ("if the pushback on hit causes the opponent to", "如果命中后推的对手"),
        ("on counter or Punish Counter", "反击或惩罚反击时"),
        ("on a mid-air hit", "空中命中时"),

        # From/to frame ranges
        ("from frame", "第"),
        ("from frames", "第"),
        ("to frame", "~"),
        ("between frames", "第"),

        # State
        ("state during execution", "状态（施放期间）"),
        ("state until their move is finished", "状态直到招式结束"),

        # Misc
        ("Simultaneously changes the properties of", "同时改变以下招式属性："),
        ("Changes the properties of", "改变以下招式属性："),
        ("change the properties of this move", "改变此招属性"),
        ("and then released", "后释放"),
        ("for more than", "超过"),
        ("Landing recovery can be canceled into", "着地硬直可取消为"),
        ("Landing recovery", "着地硬直"),
        ("on the ground", "在地面"),
        ("is standing", "站立"),
        ("increases by", "增加"),
        ("absorbs a hit", "承受一次攻击"),
        ("absorbs the hit", "承受攻击"),
        ("version", "版本"),
        ("the attack", "攻击"),
        ("Adds a timer set", "追加计时器"),
        ("Adds", "追加"),
        ("the pushback", "推后距离"),
        ("properties are enhanced when a", "属性在持有"),
        ("is held", "时强化"),

        # still 
        ("when hitting", "命中时"),
        ("if the first attack", "如果第1段攻击"),
        ("if the 1st attack", "如果第1段攻击"),
        ("if the attack", "如果攻击"),
        ("if the opponent", "如果对手"),
        ("on the", "于第"),
        ("on frame", "于第"),
        ("or on the next frame", "或下一帧"),
        ("when an attack is absorbed", "当攻击被承受时"),
    ]

    for en, zh in long_pairs:
        s = s.replace(en, zh)

    # === 阶段2: word-boundary正则翻译 ===
    regex_pairs = [
        (r'\bForces a\b', '产生'),
        (r'\bProduces a\b', '产生'),
        (r'\bCan be\b', '可以'),
        (r'\bCan only be\b', '只能'),
        (r'\bCan only\b', '只能'),
        (r'\bCan\b', '可以'),
        (r'\bOnly the\b', '只有'),
        (r'\bOnly\b', '仅'),
        (r'\bDoes\b', '造成'),
        (r'\bhitting\b', '命中'),
        (r'\bhits\b', '段'),
        (r'\bhit\b', '命中'),
        (r'\bwhen\b', '当'),
        (r'\bWhen\b', '当'),
        (r'\bfrom\b', '从'),
        (r'\bif\b', '如果'),
        (r'\bIf\b', '如果'),
        (r'\binto\b', '为'),
        (r'\bthe\b', ''),
        (r'\bThe\b', ''),
        (r'\band\b', '和'),
        (r'\bor\b', '或'),
        (r'\bis\b', ''),
        (r'\bare\b', ''),
        (r'\bon\b', '于'),
        (r'\bfor\b', ''),
        (r'\bwith\b', '使用'),
        (r'\bat\b', '于'),
        (r'\bto\b', '到'),
        (r'\bby\b', ''),
        (r'\ban\b', ''),
        (r'\ba\b', ''),
        (r'\bnot\b', '不'),
        (r'\bNot\b', '不'),
        (r'\bbut\b', '但'),
        (r'\bhas\b', '拥有'),
        (r'\bHas\b', '拥有'),
        (r'\bduring\b', '期间'),
        (r'\bDuring\b', '期间'),
        (r'\bafter\b', '之后'),
        (r'\bAfter\b', '之后'),
        (r'\bbefore\b', '之前'),
        (r'\bBefore\b', '之前'),
        (r'\bbetween\b', '之间'),
        (r'\buntil\b', '直到'),
        (r'\bover\b', '超过'),
        (r'\balso\b', '也'),
        (r'\bAlso\b', '也'),
        (r'\beven\b', '即使'),
        (r'\bmore\b', '更多'),
        (r'\bthan\b', ''),
        (r'\bonce\b', '一旦'),
        (r'\bOnce\b', '一旦'),
        (r'\bTwice\b', '两次'),
        (r'\bonly\b', '仅'),
        (r'\balways\b', '始终'),
        (r'\bAlways\b', '始终'),
        (r'\bnext\b', '下一'),
        (r'\bfirst\b', '第1'),
        (r'\bFirst\b', '第1'),
        (r'\bsecond\b', '第2'),
        (r'\bSecond\b', '第2'),
        (r'\bfinal\b', '最终'),
        (r'\blast\b', '最后'),
        (r'\blast\b', '最后'),
        (r'\bactive\b', '持续'),
        (r'\bopponent\b', '对手'),
        (r'\bplayer\b', '玩家'),
        (r'\battack\b', '攻击'),
        (r'\bAttack\b', '攻击'),
        (r'\bdamage\b', '伤害'),
        (r'\bDamage\b', '伤害'),
        (r'\bchanges\b', '变化'),
        (r'\bChanges\b', '变化'),
        (r'\badded\b', '追加'),
        (r'\bAdded\b', '追加'),
        (r'\bcauses\b', '导致'),
        (r'\bcause\b', '导致'),
        (r'\bperformed\b', '施放'),
        (r'\bperform\b', '施放'),
        (r'\bblocked\b', '被防御'),
        (r'\bmisses\b', '落空'),
        (r'\bmiss\b', '落空'),
        (r'\bwhiff\b', '落空'),
        (r'\bwhiffs\b', '落空'),
        (r'\bwhiffing\b', '落空'),
        (r'\blanding\b', '着地'),
        (r'\bLanding\b', '着地'),
        (r'\btime\b', '时间'),
        (r'\bextended\b', '延长'),
        (r'\bincreased\b', '增加'),
        (r'\breduced\b', '减少'),
        (r'\bbecomes\b', '变为'),
        (r'\bground\b', '地面'),
        (r'\bGround\b', '地面'),
        (r'\bfalling\b', '下落'),
        (r'\brotating\b', '旋转'),
        (r'\bspinning\b', '旋转'),
        (r'\bstanding\b', '站立'),
        (r'\bStanding\b', '站立'),
        (r'\bcrouching\b', '蹲下'),
        (r'\bCrouching\b', '蹲下'),
        (r'\bclose range\b', '近距离'),
        (r'\bfar range\b', '远距离'),
        (r'\bairborne\b', '空中状态'),
        (r'\bmid-air\b', '空中'),
        (r'\bbutton\b', '按键'),
        (r'\bdirection\b', '方向'),
        (r'\bdistance\b', '距离'),
        (r'\bstrength\b', '强度'),
        (r'\bheight\b', '高度'),
        (r'\btechnique\b', '技能'),
        (r'\bmove\b', '招式'),
        (r'\bMove\b', '招式'),
        (r'\brecovery\b', '硬直'),
        (r'\bRecovery\b', '硬直'),
        (r'\bstartup\b', '发生'),
        (r'\bStart up\b', '发生帧'),
        (r'\bexecution\b', '施放'),
        (r'\bactivated\b', '激活'),
        (r'\bactivates\b', '触发'),
        (r'\btransition\b', '转移'),
        (r'\bTransition\b', '转移'),
        (r'\btransitions\b', '转移'),
        (r'\bTransitions\b', '转移'),
        (r'\breleased\b', '释放'),
        (r'\bheld\b', '按住'),
        (r'\bblocking\b', '防御'),
        (r'\bblock\b', '防御'),
        (r'\bsuccessful\b', '成功'),
        (r'\bconnects\b', '打中'),
        (r'\bconnect\b', '接触'),
        (r'\bcontinue\b', '继续'),
        (r'\bcontinues\b', '继续'),
        (r'\bextend\b', '延长'),
        (r'\bextends\b', '延长'),
        (r'\bremains\b', '维持'),
        (r'\bdepending\b', '取决于'),
        (r'\binputted\b', '输入'),
        (r'\binput\b', '输入'),
        (r'\brepresent\b', '表示'),
    ]

    for pattern, repl in regex_pairs:
        s = re.sub(pattern, repl, s)

    # 清理多余空格
    s = re.sub(r'  +', ' ', s)
    s = s.strip()

    return s


def process_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    for section in data.get('sections', []):
        for row in section.get('rows', []):
            row['notes'] = safe_replace_notes(row.get('notes', ''))

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    files = glob.glob(os.path.join(FRAME_DIR, "*.json"))
    print(f"第二轮补充翻译 - {len(files)} 个文件")

    for filepath in sorted(files):
        name = os.path.splitext(os.path.basename(filepath))[0]
        process_file(filepath)
        print(f"  ✅ {name}")

    # 统计
    total = 0
    en = 0
    for filepath in sorted(files):
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for section in data.get('sections', []):
            for row in section.get('rows', []):
                n = row.get('notes', '')
                if n:
                    total += 1
                    if any(c.isascii() and c.isalpha() for c in n):
                        en += 1
    print(f"\n完成！备注总数: {total}, 仍含英文: {en}")


if __name__ == '__main__':
    main()
