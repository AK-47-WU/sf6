#!/usr/bin/env python3
"""
精准翻译帧数据JSON - 使用正则word boundary，不破坏专有名词
策略：
  - section名: 精确映射6个值
  - 招式名(name): 翻译通用部分（站/蹲/跳+拳脚），保留专有招式名
  - 判定(type): 精确映射有限集合
  - 备注(notes): 仅翻译SF6游戏术语短语，不碰通用小词(on/in/the/a等)
"""

import json
import glob
import os
import re

FRAME_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frame_data")

# ===== Section名 =====
SECTION_MAP = {
    "Normal Moves": "通常技",
    "Unique Attacks": "特殊技",
    "Special Moves": "必杀技",
    "Super Arts": "超级必杀技",
    "Throws": "投技",
    "Common Moves": "通用动作",
    "必殺技": "必杀技",
    "スーパーアーツ": "超级必杀技",
    "投げ": "投技",
    "共通システム": "通用动作",
}

# ===== 判定(type) - 使用精确映射 =====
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
    "投げ": "投技",
    "飛び道具": "飞行道具",
    "上段・飛び道具": "上段·飞行道具",
    "中段・飛び道具": "中段·飞行道具",
    "下段・飛び道具": "下段·飞行道具",
    "上段・空中飛び道具": "上段·空中飞行道具",
}

def translate_type(t):
    if not t:
        return t
    prefix = ''
    val = t
    if val.startswith('*'):
        prefix = '*'
        val = val[1:]
    if val in TYPE_MAP:
        return prefix + TYPE_MAP[val]
    # 处理复合类型 HighMid, MidLow 等
    singles = {"High": "上段", "Mid": "中段", "Low": "下段"}
    parts = re.findall(r'High|Mid|Low', val)
    if parts and ''.join(parts) == val:
        return prefix + ''.join(singles[p] for p in parts)
    return t

# ===== 招式名翻译 =====
def translate_move_name(name):
    """只翻译通用部分，保留专有名词"""
    s = name
    # 按钮+方向组合
    exact_moves = [
        # ===== 日文帧数据/常用系统名 =====
        ("モダン操作", "现代操作"),
        ("クラシック操作", "经典操作"),
        ("ダイナミック操作", "动感操作"),
        ("立ち弱P", "站轻拳"),
        ("立ち中P", "站中拳"),
        ("立ち強P", "站重拳"),
        ("立ち弱K", "站轻脚"),
        ("立ち中K", "站中脚"),
        ("立ち強K", "站重脚"),
        ("しゃがみ弱P", "蹲轻拳"),
        ("しゃがみ中P", "蹲中拳"),
        ("しゃがみ強P", "蹲重拳"),
        ("しゃがみ弱K", "蹲轻脚"),
        ("しゃがみ中K", "蹲中脚"),
        ("しゃがみ強K", "蹲重脚"),
        ("ジャンプ弱P", "跳轻拳"),
        ("ジャンプ中P", "跳中拳"),
        ("ジャンプ強P", "跳重拳"),
        ("ジャンプ弱K", "跳轻脚"),
        ("ジャンプ中K", "跳中脚"),
        ("ジャンプ強K", "跳重脚"),
        ("前方ステップ", "前冲"),
        ("後方ステップ", "后撤"),
        ("前ジャンプ", "前跳"),
        ("後ろジャンプ", "后跳"),
        ("垂直ジャンプ", "垂直跳"),
        ("ハイジャンプ", "大跳"),
        ("ドライブインパクト", "斗气迸放"),
        ("ドライブパリィ", "斗气招架"),
        ("ジャストパリィ", "完美招架"),
        ("パリィドライブラッシュ", "招架斗气冲锋"),
        ("キャンセルドライブラッシュ", "斗气冲锋取消"),
        ("ドライブラッシュ", "斗气冲锋"),
        ("ドライブリバーサル", "斗气反攻"),
        ("投げ抜け", "拆投"),
        ("通常投げ", "普通投"),
        ("前投げ", "前投"),
        ("後ろ投げ", "后投"),
        ("オーバードライブ", "OD"),
        ("スーパーアーツ", "超级必杀技"),
        ("クリティカルアーツ", "临界必杀技"),
        ("弱 ", "轻 "),
        ("中 ", "中 "),
        ("強 ", "重 "),
        ("弱", "轻"),
        ("強", "重"),

        # ===== 英文帧数据/常用系统名 =====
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
        ("Forward Throw", "前投"),
        ("Back Throw", "后投"),
        ("Forward Dash", "前冲"),
        ("Backward Dash", "后撤"),
        ("Forward Jump", "前跳"),
        ("Backward Jump", "后跳"),
        ("Neutral Jump", "垂直跳"),
        ("High Jump", "大跳"),
        ("(When near opponent)", "（近身时）"),
        ("Drive Impact", "斗气迸放"),
        ("Drive Parry", "斗气招架"),
        ("Perfect Parry", "完美招架"),
        ("Parry Drive Rush", "招架斗气冲锋"),
        ("Cancel Drive Rush", "斗气冲锋取消"),
        ("Drive Rush", "斗气冲锋"),
        ("Drive Reversal", "斗气反攻"),
        ("Throw Escape", "拆投"),
    ]
    for en, zh in exact_moves:
        s = s.replace(en, zh)
    return s

# ===== 备注翻译 - 使用word boundary正则 =====
def translate_notes(text):
    if not text:
        return text
    s = text

    # 完整短语替换（从长到短，使用replace安全替换完整句子）
    phrase_pairs = [
        # === 日文官方系统名/帧数据词 ===
        ("キャンセルドライブラッシュ", "斗气冲锋取消"),
        ("パリィドライブラッシュ", "招架斗气冲锋"),
        ("キャンセルラッシュ", "斗气冲锋取消"),
        ("ラッシュキャンセル", "斗气冲锋取消"),
        ("パリィラッシュ", "招架斗气冲锋"),
        ("インパクト返し", "迸放返"),
        ("ドライブインパクト", "斗气迸放"),
        ("ドライブリバーサル", "斗气反攻"),
        ("ドライブパリィ", "斗气招架"),
        ("ジャストパリィ", "完美招架"),
        ("Dラッシュ", "斗气冲锋"),
        ("ドライブラッシュ", "斗气冲锋"),
        ("ドライブゲージ", "斗气槽"),
        ("Dゲージ", "D槽"),
        ("インパクト", "斗气迸放"),
        ("バーンアウト状態", "虚损状态"),
        ("バーンアウト", "虚损"),
        ("スーパーアーツゲージ", "超级必杀槽"),
        ("スーパーアーツ", "超级必杀技"),
        ("クリティカルアーツ", "临界必杀技"),
        ("オーバードライブ版", "OD版"),
        ("オーバードライブ", "OD"),
        ("パニッシュカウンター", "确反康"),
        ("カウンターヒット", "打康"),
        ("アーマーブレイク", "破霸体"),
        ("モダン操作", "现代操作"),
        ("クラシック操作", "经典操作"),
        ("ダイナミック操作", "动感操作"),
        ("投げ抜け", "拆投"),
        ("通常投げ", "普通投"),
        ("コマンド投げ", "指令投"),
        ("コマ投げ", "指令投"),
        ("空中投げ", "空投"),
        ("連打キャンセル", "连打取消"),
        ("通常キャンセル", "通常取消"),
        ("キャンセル", "取消"),
        ("ヒット確認", "确认"),
        ("単発確認", "单发确认"),
        ("空中ヒット", "空中命中"),
        ("地上ヒット", "地面命中"),
        ("ガード硬直差", "防御硬直差"),
        ("ヒット硬直差", "命中硬直差"),
        ("硬直差", "硬直差"),
        ("全体フレーム", "全体帧"),
        ("有利フレーム", "有利帧"),
        ("不利フレーム", "不利帧"),
        ("フレーム", "帧"),
        ("発生", "发生"),
        ("持続", "持续"),
        ("硬直", "硬直"),
        ("全体", "全体"),
        ("ガード", "防御"),
        ("ヒット", "命中"),
        ("コンボ", "连段"),
        ("コンボ補正", "连段补正"),
        ("根性補正", "根性补正"),
        ("最低保証", "最低保证"),
        ("補正", "补正"),
        ("削りKO", "削血KO"),
        ("削り", "削血"),
        ("受け身不能", "不可受身"),
        ("後ろ受け身", "后受身"),
        ("その場受け身", "原地受身"),
        ("起き上がり", "起身"),
        ("受け身", "受身"),
        ("追撃可能", "可追击"),
        ("投げ間合い", "投技距离"),
        ("画面端", "版边"),
        ("壁際", "版边"),
        ("密着", "贴身"),
        ("先端当て", "末端命中"),
        ("持続当て", "持续命中"),
        ("先端", "末端"),
        ("空振り", "挥空"),
        ("スカり", "挥空"),
        ("後に", "后"),
        ("後", "后"),
        ("場合", "时"),
        ("相手", "对手"),

        # === 日文wiki/社区俗称 ===
        ("遅らせグラップ", "延迟拆投"),
        ("詐欺重ね", "安全压起身"),
        ("フレームトラップ", "帧陷阱"),
        ("ジャストパリィ", "完美招架"),
        ("ジャスパ", "完美招架"),
        ("生ラッシュ", "裸绿冲"),
        ("中足ラッシュ", "中足绿冲"),
        ("キャンラ", "斗气冲锋取消"),
        ("Dリバ", "斗气反攻"),
        ("リバサ", "起身反击"),
        ("リバーサル", "反击"),
        ("パニカン", "确反康"),
        ("グラップ", "拆投"),
        ("ぶっ放し", "裸放"),
        ("ぶっぱ", "裸放"),
        ("反撃確定", "确反"),
        ("確定反撃", "确定反击"),
        ("確反なし", "无确反"),
        ("確反あり", "有确反"),
        ("確反", "确反"),
        ("スカ確", "挥空确反"),
        ("小足", "蹲轻脚"),
        ("中足", "蹲中脚"),
        ("大足", "蹲重脚"),
        ("立ちコパ", "站轻拳"),
        ("しゃがコパ", "蹲轻拳"),
        ("コパン", "轻拳"),
        ("コパ", "轻拳"),
        ("コア", "轻脚"),
        ("詐欺飛び", "安全跳"),
        ("安全飛び", "安全跳"),
        ("シミー", "骗拆"),
        ("当て投げ", "打投"),
        ("打撃投げ", "打击投"),
        ("柔道", "柔道"),
        ("起き攻め", "压起身"),
        ("持続重ね", "压持续"),
        ("重ね", "压起身"),
        ("めくり", "逆向"),
        ("対空ずらし", "对空择"),
        ("対空", "对空"),
        ("空対空", "空对空"),
        ("弾抜け", "穿波"),
        ("弾消し", "消波"),
        ("ゲージ回収", "回收槽"),
        ("差し返し", "差返"),
        ("差し込み", "插招"),
        ("差し合い", "立回"),
        ("置き技", "置招"),
        ("牽制", "牵制"),
        ("暴れ潰し", "压抢招"),
        ("暴れ", "抢招"),
        ("入れ込み", "预输入"),
        ("仕込み", "预埋"),
        ("わからん殺し", "知识杀"),
        ("知識殺し", "知识杀"),
        ("セットプレイ", "固定套路"),
        ("立ち回り", "立回"),
        ("トレモ", "练习模式"),
        ("キーディス", "按键显示"),
        ("ランクマ", "排位"),
        ("ワンボタン", "一键"),
        ("リーサル", "斩杀"),

        # === 操作模式 ===
        ("With Classic Controls", "经典操作时"),
        ("With Modern Controls", "现代操作时"),
        ("With Dynamic Controls", "动感操作时"),

        # === 完美招架 ===
        ("The player on the receiving end of a Perfect Parry cannot perform a Drive Rush cancel or a normal cancel from it.", 
         "被完美招架的一方无法进行斗气冲锋取消或通常取消。"),
        ("The player on the receiving end of a Perfect Parry cannot perform a Drive Rush cancel or a normal cancel from it",
         "被完美招架的一方无法进行斗气冲锋取消或通常取消"),
        ("No screen freeze occurs.", "不产生画面停顿。"),
        ("No screen freeze occurs", "不产生画面停顿"),
        ("Screen freeze occurs until the", "画面停顿直到"),
        ("Perfect Parry activates when an attack connects during frames", "完美招架在以下帧命中时触发：第"),
        ("added on Perfect Parry", "完美招架时追加"),
        ("during a Perfect Parry", "完美招架期间"),
        ("Perfect Parry", "完美招架"),

        # === 连打取消 ===
        ("Can be rapid canceled", "可连打取消"),

        # === 无敌 ===
        ("Completely invincible from frames", "完全无敌 第"),
        ("Completely invincible", "完全无敌"),
        ("Fully invincible from frames", "完全无敌 第"),
        ("Fully invincible from frame", "完全无敌 第"),
        ("Fully invincible for", "完全无敌"),
        ("Invincible to strikes and projectiles from frames", "打击·飞行道具无敌 第"),
        ("Invincible to strikes and projectiles from frame", "打击·飞行道具无敌 第"),
        ("Invincible to strikes and throws from frames", "打击·投技无敌 第"),
        ("Invincible to strikes and throws between frames", "打击·投技无敌 第"),
        ("Invincible to strikes and throws from frame", "打击·投技无敌 第"),
        ("Invincible to projectiles from frames", "飞行道具无敌 第"),
        ("Invincible to projectiles from frame", "飞行道具无敌 第"),
        ("Invincible to low attacks from frames", "下段无敌 第"),
        ("Invincible to mid-air attacks from frames", "空中攻击无敌 第"),
        ("Invincible against mid-air projectiles and strikes with mid-air hitboxes from frames", "空中飞行道具·空中判定打击无敌 第"),
        ("Invincible against mid-air projectiles and strikes with mid-air hitboxes from frame", "空中飞行道具·空中判定打击无敌 第"),
        ("Invincible against strikes and throws from frames", "打击·投技无敌 第"),
        ("Invincible against strikes from the knee and up from frames", "膝盖以上打击无敌 第"),
        ("Invincible against projectiles from frames", "飞行道具无敌 第"),
        ("Invincible against projectiles from frame", "飞行道具无敌 第"),
        ("invincible against mid-air projectiles and strikes with mid-air hitboxes from frames", "空中飞行道具·空中判定打击无敌 第"),
        ("Invincible from frames", "无敌 第"),
        ("Invincible from frame", "无敌 第"),

        # === 体术无敌 ===
        ("The upper part of Manon's body is invincible against mid-air projectiles and strikes with mid-air hitboxes from frames", "Manon上半身空中飞行道具·空中判定打击无敌 第"),
        ("Bottom half of the body is projectile invincible from frames", "下半身飞行道具无敌 第"),
        ("Projectile invincibility from frames", "飞行道具无敌 第"),
        ("Projectile invincible from frames", "飞行道具无敌 第"),
        ("Projectile invincibility from frame", "飞行道具无敌 第"),
        ("Projectile invincible from frame", "飞行道具无敌 第"),
        ("Lower body is invincible", "下半身无敌"),
        ("Upper body has", "上半身拥有"),
        ("Feet are invincible between frames", "脚部无敌 第"),
        ("Throw invincible from frames", "投技无敌 第"),
        ("Throw invincible from frame", "投技无敌 第"),
        ("does not hit against moves invincible", "不命中无敌招式"),

        # === 霸体 ===
        ("Super Armor for", "霸体承受"),
        ("Super Armor", "霸体"),
        ("super armor", "霸体"),
        ("hit of super armor is added", "段霸体追加"),
        ("full body armor properties", "全身霸体属性"),
        ("Armor Break", "破霸体"),
        ("armor break", "破霸体"),
        ("armor hit", "霸体命中"),

        # === 命中效果 ===
        ("Produces a wall splat on hit", "命中时产生贴墙"),
        ("Produces a slam knockdown on hit", "命中时产生叩地倒地"),
        ("Produces a knockdown on hit", "命中时产生倒地"),
        ("Produces a Hard Knockdown", "产生硬倒地"),
        ("Produces a hard knockdown", "产生硬倒地"),
        ("Forces a Hard Knockdown on", "产生硬倒地"),
        ("Forces a Hard Knockdown", "产生硬倒地"),
        ("forces a Hard Knockdown", "产生硬倒地"),
        ("Hard Knockdown", "硬倒地"),
        ("hard knockdown", "硬倒地"),
        ("Knockdown time extended when the attack lands as a Punish Counter", "确反康命中时倒地时间延长"),
        ("Knockdown time extended when", "倒地时间延长，当"),
        ("Knockdown time extended", "倒地时间延长"),
        ("Knockdown on", "倒地"),
        ("Knockdown when", "倒地，当"),
        ("knockdown", "倒地"),
        
        ("Produces a blowback", "产生吹飞"),
        ("Forces a blowback", "产生吹飞"),
        ("blowback time is increased when hitting the opponent from the front", "正面命中时吹飞时间增加"),
        ("Blowback time increased when hitting from close range", "近距离命中时吹飞时间增加"),
        ("blowback time is increased when", "吹飞时间增加，当"),
        ("Blowback time increased", "吹飞时间增加"),
        ("Blowback", "吹飞"),
        ("blowback", "吹飞"),

        ("Produces a crumple stun for", "产生腹崩，持续"),
        ("Produces a crumple stun if the attack lands as a Punish Counter", "确反康命中时产生腹崩"),
        ("Produces a crumple stun if the", "产生腹崩，如果"),
        ("Produces a crumple stun on", "产生腹崩"),
        ("Produces a crumple stun when the attack lands as a Punish Counter", "确反康命中时产生腹崩"),
        ("Produces a crumple stun", "产生腹崩"),
        ("produces a crumple stun on", "产生腹崩"),
        ("produces a crumple stun", "产生腹崩"),
        ("Causes a crumple stun when the attack lands as a Punish Counter", "确反康命中时产生腹崩"),
        ("Causes a crumple stun", "产生腹崩"),
        ("crumple stun", "腹崩"),
        ("crumple state", "腹崩状态"),
        ("Crumple state", "腹崩状态"),

        ("Produces a floor bounce", "产生地面弹起"),
        ("Produces a ground bound during a mid-air hit", "空中命中时产生地面弹起"),
        ("Produces a ground bound on the final hit", "最终段产生地面弹起"),
        ("Produces a ground bound on", "产生地面弹起"),
        ("Produces a ground bound when hitting a mid-air opponent", "命中空中对手时产生地面弹起"),
        ("Produces a ground bound", "产生地面弹起"),
        ("produces a ground bound", "产生地面弹起"),
        ("Forces a ground bound if", "产生地面弹起，如果"),
        ("Forces a ground bound", "产生地面弹起"),
        ("ground bounding effect", "地面弹起效果"),
        ("ground bound", "地面弹起"),
        ("has ground bounding effect", "拥有地面弹起效果"),
        ("Adds a ground bounding effect during a mid-air hit", "空中命中时追加地面弹起效果"),
        ("Adds a ground bounding effect on hit", "命中时追加地面弹起效果"),

        ("wall splat", "贴墙"),
        ("Wall Splat", "贴墙"),
        ("Wall splat effect added on", "追加贴墙效果"),
        ("wall bounce", "墙弹"),
        ("connect with the stage wall", "接触场地墙壁时"),

        ("juggle state", "浮空状态"),
        ("Juggle state", "浮空状态"),
        ("juggle", "浮空追击"),

        # === 空中判定 ===
        ("Considered airborne from frames", "视为空中状态 第"),
        ("Considered airborne from frame", "视为空中状态 第"),
        ("Considered airborn from frames", "视为空中状态 第"),
        ("Considered airborn from frame", "视为空中状态 第"),
        ("Considered airborne after frame", "视为空中状态 第"),
        ("Considered airborne on frame", "视为空中状态 第"),
        ("Is considered airborne from frame", "视为空中状态 第"),
        ("is considered airborne from frame", "视为空中状态 第"),

        # === 反击 ===
        ("Properties change to the following when the attack lands as a Punish Counter", "确反康命中时属性变为以下数值"),
        ("Properties change to the following when", "以下情况时属性变化："),
        ("the attack lands as a Punish Counter", "确反康命中时"),
        ("attack lands as a Punish Counter", "确反康命中时"),
        ("lands as a Punish Counter", "确反康命中时"),
        ("Counter Hit", "打康"),
        ("counter hit", "打康"),
        ("Punish Counter", "确反康"),
        ("punish counter", "确反康"),
        ("as a counter", "反击时"),
        ("for a counter", "反击时"),
        ("counter", "反击"),

        # === Drive系统 ===
        ("Parry Drive Rush", "招架斗气冲锋"),
        ("Cancel Drive Rush", "斗气冲锋取消"),
        ("Drive Rush cancel", "斗气冲锋取消"),
        ("Drive Gauge", "斗气槽"),
        ("Drive Parry", "斗气招架"),
        ("Drive Rush", "斗气冲锋"),
        ("Drive Impact", "斗气迸放"),
        ("Drive Reversal", "斗气反攻"),
        ("Always in Burnout state", "始终处于虚损状态"),
        ("Burnout state", "虚损状态"),
        ("Burnout", "虚损"),
        ("burnout", "虚损"),
        ("Super Art gauge", "超级必杀槽"),
        ("Super Art or Critical Art", "超级必杀技或临界必杀技"),
        ("Critical Art", "临界必杀技"),
        ("Super Art", "超级必杀技"),

        # === 取消 ===
        ("canceled into", "取消为"),
        ("canceled on", "取消于"),
        ("canceled by", "取消为"),
        ("canceled", "取消"),
        ("cancelable", "可取消"),
        ("cancel", "取消"),
        ("Cancel", "取消"),
        ("normal cancel", "通常取消"),

        # === 硬直/帧 ===
        ("frames of recovery added when", "帧额外硬直追加，当"),
        ("frames of recovery added", "帧额外硬直"),
        ("frames of recovery", "帧硬直"),
        ("Recovery is reduced by", "硬直减少"),
        ("Recovery reduced by", "硬直减少"),
        ("Recovery added by", "追加硬直"),
        ("Recovery increased by", "硬直增加"),
        ("recovery is reduced by", "硬直减少"),
        ("recovery added", "额外硬直"),
        ("recovery over", "硬直结束"),
        ("recovery", "硬直"),
        ("Recovery", "硬直"),
        ("active frame", "持续帧"),
        ("frame advantage", "帧有利"),

        # === 命中/防御 ===
        ("Minimum guaranteed damage", "最低保证伤害"),
        ("on hit", "命中时"),
        ("On hit", "命中时"),
        ("on block", "防御时"),
        ("on whiff", "落空时"),
        ("chip damage", "削血伤害"),
        ("overhead", "中段"),
        ("Overhead", "中段"),

        # === 状态 ===
        ("Forces a spinning knockdown", "产生旋转倒地"),
        ("Forces the opponent into a standing position", "迫使对手站立"),
        ("forces the opponent into a standing position", "迫使对手站立"),
        ("into a standing position", "转为站立状态"),
        ("mid-air opponent", "空中对手"),
        ("mid-air hit", "空中命中"),
        ("mid-air combo", "空中连段"),
        ("mid-air", "空中"),
        ("grounded opponent", "地面对手"),
        ("opponent", "对手"),
        ("the attack misses", "攻击落空时"),
        ("the attack hits", "攻击命中时"),
        ("the attack lands", "攻击命中时"),

        # === 按键操作 ===
        ("Holding the button continues the action", "按住按键延续动作"),
        ("Hold the button for over", "按住按键超过"),
        ("Hold the button for more than", "按住按键超过"),
        ("Hold the button for", "按住按键"),
        ("Hold down the button during the technique", "技能期间按住按键"),
        ("Hold down the button for over", "按住按键超过"),
        ("Hold down the button", "按住按键"),
        ("Hold down on the stick during the move", "招式期间按住摇杆"),
        ("Hold and release the button for", "按住并释放按键"),
        ("hold Down", "按住下方向"),
        ("If the button is held", "如果按住按键"),
        ("if the button is held", "如果按住按键"),
        ("When the button is held", "按住按键时"),
        ("the button is released", "释放按键"),
        ("Pressing a direction on", "输入方向于"),
        ("Press left or right during the", "期间按左或右"),
        ("Press left or right", "按左或右"),
        ("Press the throw button again during the animation for", "动画期间再次按投键"),
        ("input the same command again", "再次输入相同指令"),

        # === 连段补正 ===
        ("Combo scaling added", "追加连段补正"),
        ("Combo scaling occurs after the", "连段补正生效于"),
        ("Combo scaling starts from the", "连段补正从"),
        ("Does not have additional combo scaling", "无额外连段补正"),
        ("Immediate Scaling added when", "立即追加补正，当"),
        ("Initial scaling of", "初始补正"),
        ("Adds immediate scaling of", "追加立即补正"),
        ("combo scaling", "连段补正"),

        # === 效果动词 ===
        ("Clashes with projectiles", "与飞行道具相消"),
        ("Fires a projectile", "发射飞行道具"),
        ("Disappears", "消失"),
        ("Properties change", "属性变化"),
        ("properties change", "属性变化"),
        ("change its properties", "改变其属性"),
        ("change properties", "改变属性"),
        ("Values do not change", "数值不变"),

        # === 毒/特殊状态 (AKI) ===
        ("Opponent enters poisoned state on contact with poison pool", "对手接触毒池后进入中毒状态"),
        ("Poison pool remains in place for", "毒池持续"),
        ("in a poisoned state", "处于中毒状态"),
        ("poisoned state", "中毒状态"),
        ("Toxic Blossom triggers", "Toxic Blossom触发"),

        # === 气流 (Rashid) ===
        ("An air current is generated during the", "期间产生气流"),
        ("Can be affected by air currents from frames", "可被气流影响 第"),
        ("Can be affected by air currents from frame", "可被气流影响 第"),
        ("Attack properties changed by air currents are active from frames", "气流改变的攻击属性生效 第"),
        ("air current", "气流"),

        # === Psycho Mine (JP/Vega) ===
        ("Detonates a Psycho Mine", "引爆Psycho Mine"),
        ("Implants a Psycho Mine", "植入Psycho Mine"),

        # === 交叉 ===
        ("Has cross-up attack properties", "拥有交叉攻击属性"),
        ("Has cross-up", "拥有交叉"),
        ("as a cross-up", "作为交叉攻击"),
        ("cross-up", "交叉"),

        # === 转移 ===
        ("Can transition to", "可转移至"),
        ("Can transition into", "可转移至"),
        ("Can only transition into", "只能转移至"),
        ("Can only transition", "只能转移"),
        ("Transitions into", "转移至"),
        ("transitions into", "转移至"),
        ("Transition into feint by holding the button", "按住按键转移至虚招"),
        ("Can go into any transition", "可进入任意转移"),
        ("Can only go into the following", "只能进入以下"),
        ("Will only transition into", "只会转移至"),
        ("Will only transition", "只会转移"),

        # === 条件 ===
        ("when performed at close range", "近距离施放时"),
        ("When performed at close range", "近距离施放时"),
        ("When activated from close range", "近距离激活时"),
        ("When activated from furthest possible range", "最远距离激活时"),
        ("at close range", "近距离"),
        ("from close range", "近距离"),
        ("close range", "近距离"),

        # === 以下不用word boundary ===
        ("Performed when there's not enough Super Gauge meter", "超级必杀槽不足时施放"),
        ("Does not go into full cinematic animation", "不进入完整过场动画"),
        ("Attack does not transition into the cinematic", "攻击不进入过场动画"),
        ("Does not hit crouching opponents", "不命中蹲下对手"),
        ("Does not hit the opponent", "不命中对手"),
        ("Does not hit an airborne opponent", "不命中空中对手"),
        ("Does not hit", "不命中"),
        ("Can perform moves from", "可从以下帧施放招式"),
        ("Can halt movement from", "可从以下帧停止移动"),
        ("a parry is input", "输入招架时"),
        ("Parry hitbox is extended for as long as the buttons are held", "按住按键时招架判定延长"),
        ("Only blocks can be performed during the recovery period", "硬直期间仅能防御"),
        ("invincibility not granted if you continue the parry", "持续招架时不给予无敌"),

        # === 数值描述 ===
        ("Values after the backslash represent", "反斜杠后的数值表示"),
        ("Values in parentheses represent", "括号内数值表示"),
        ("Values represent", "数值表示"),
        ("Frame data displays the shortest distance", "帧数据显示最短距离"),
        ("Start up changes depending on the distance from the opponent", "发生帧根据与对手距离变化"),
        ("Start up value is upon being activated", "发生帧为激活时数值"),

        # === Drink/Medal (Jamie/Elena系统) ===
        ("Temporarily raises Drink level", "临时提升醉意等级"),
        ("Damage increases in line with Drink level", "伤害随醉意等级提升"),
        ("Adds a Drink level on hit", "命中时增加醉意等级"),
        ("Adds one Drink level on hit", "命中时增加一级醉意等级"),
        ("If Drink level is already at", "如果醉意等级已达"),
        ("Drink Level", "醉意等级"),
        ("Drink level", "醉意等级"),
        ("Available at Drink Level", "要求醉意等级"),
        ("Medal Level", "奖牌等级"),
        ("Medal level increases by a single level", "奖牌等级提升一级"),
        ("Medal level", "奖牌等级"),
        ("Damage increases the higher the Medal level", "伤害随奖牌等级提高"),

        # === 风破系统 (AKI) ===
        ("when Fuha is stocked", "有风破存量时"),
        ("Fuha stock", "风破存量"),

        # === 电刃蓄力 (Ryu) ===
        ("Denjin Charge stock added on the", "电刃蓄力存量增加于"),
        ("Denjin Charge stock can be held at a time", "同时可持有电刃蓄力存量"),
        ("Denjin Charge", "电刃蓄力"),

        # === 相扑魂 (Honda) ===
        ("Stocks Sumo Spirit on hit", "命中时蓄积相扑魂"),
        ("if Sumo Spirit is active", "在相扑魂激活时"),
        ("Sumo Spirit", "相扑魂"),

        # === 风之衣 (Lily) ===
        ("adds a Windclad stock on hit", "命中时增加风之衣存量"),
        ("Windclad Stock", "风之衣存量"),
        ("Windclad stock", "风之衣存量"),

        # === 通用 ===
        ("Overdrive version included", "含OD版本"),
        ("Overdrive included", "含OD版"),
        ("successful hit", "成功命中"),
        ("special move", "必杀技"),
        ("special moves", "必杀技"),
        ("unique attack", "特殊技"),
        ("normal cancel", "通常取消"),
        ("normal move", "通常技"),
    ]

    for en, zh in phrase_pairs:
        s = s.replace(en, zh)

    # 使用word boundary进行单词级翻译(不会破坏专有名词内部)
    word_pairs = [
        (r'(?<=[\u4e00-\u9fffA-Za-z0-9])の(?=[\u4e00-\u9fff\u30a0-\u30ffA-Za-z0-9])', '的'),
        (r'(?<=[\u4e00-\u9fffA-Za-z0-9])と(?=[\u4e00-\u9fff\u30a0-\u30ffA-Za-z0-9])', '和'),
        (r'\bCDR\b', '斗气冲锋取消'),
        (r'\bPDR\b', '招架斗气冲锋'),
        (r'\bDI\b', '斗气迸放'),
        (r'\bDR\b', '斗气冲锋'),
        (r'\bhits\b', '段'),
        (r'\bdamage\b', '伤害'),
        (r'\bDamage\b', '伤害'),
        (r'\bframes\b', '帧'),
        (r'\bframe\b', '帧'),
        (r'\bProjectile\b', '飞行道具'),
        (r'\bprojectiles\b', '飞行道具'),
        (r'\bprojectile\b', '飞行道具'),
        (r'\bstrikes\b', '打击'),
        (r'\bstrike\b', '打击'),
        (r'\bthrows\b', '投技'),
        (r'\bthrow\b', '投技'),
        (r'\bInvincible\b', '无敌'),
        (r'\binvincible\b', '无敌'),
        (r'\binvincibility\b', '无敌'),
        (r'\bairborne\b', '空中状态'),
        (r'\bTimer\b', '计时器'),
        (r'\btimer\b', '计时器'),
        (r'\bconsumed\b', '消耗'),
        (r'\bConsumes\b', '消耗'),
        (r'\bOverall\b', '全体'),
        (r'\boverhead\b', '中段'),
    ]

    for pattern, repl in word_pairs:
        s = re.sub(pattern, repl, s)

    return s


def translate_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    for section in data.get('sections', []):
        section['name'] = SECTION_MAP.get(section['name'], section['name'])
        for row in section.get('rows', []):
            row['name'] = translate_move_name(row.get('name', ''))
            row['type'] = translate_type(row.get('type', ''))
            row['notes'] = translate_notes(row.get('notes', ''))

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    files = glob.glob(os.path.join(FRAME_DIR, "*.json"))
    print(f"精准翻译 - 找到 {len(files)} 个文件")

    for filepath in sorted(files):
        name = os.path.splitext(os.path.basename(filepath))[0]
        translate_file(filepath)
        print(f"  ✅ {name}")

    # 统计残留
    total_notes = 0
    en_notes = 0
    for filepath in sorted(files):
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for section in data.get('sections', []):
            for row in section.get('rows', []):
                n = row.get('notes', '')
                if n:
                    total_notes += 1
                    if any(c.isascii() and c.isalpha() for c in n):
                        en_notes += 1

    print(f"\n翻译完成！")
    print(f"含备注的招式: {total_notes}")
    print(f"仍含英文的备注: {en_notes} (多为招式专有名词)")


if __name__ == '__main__':
    main()
