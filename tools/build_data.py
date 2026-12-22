# -*- coding: utf-8 -*-
"""生成 data/ 下的词库/表达库/场景库
- 音标：有道(带词重音)优先，失败回落 eng_to_ipa 离线，统一转台湾 KK
- 中文/例句：手工撰写，面向通用英语学习者
用法: python build_data.py
"""
import os, sys, json, re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 项目根（脚本在 tools/ 下）
sys.path.insert(0, HERE)  # kk.py 已随项目附带
import kk
import eng_to_ipa as eipa

DATA = os.path.join(HERE, 'data')
os.makedirs(DATA, exist_ok=True)

_MEM = {}
_SKIP = {'a', 'an', 'the'}


def _one(word):
    lw = word.lower().strip()
    if lw in _SKIP:
        return ''
    if lw in _MEM:
        return _MEM[lw]
    res = ''
    try:
        e = kk.lookup(lw)
        us = (e or {}).get('us') or ''
        # 有道对短语会返回 "ə; e" 这种拼接噪音，或含分号的，视为失败
        if 'error' not in e and us and ';' not in us:
            res = kk.to_kk(us)
    except Exception:
        res = ''
    if not res or res.strip('/').strip() == '':
        ipa = eipa.convert(lw)
        if '*' not in ipa and ';' not in ipa:
            res = '/' + ipa + '/'
    _MEM[lw] = res
    return res


def kk_line(text):
    """整句逐词音标（按空格切词，短语不会被拼成垃圾）"""
    parts = []
    for w in re.findall(r"[A-Za-z][A-Za-z']*", text):
        k = _one(w).strip('/')
        if k:
            parts.append(k)
    return ' '.join(parts)


# ============ 词库 ============
# (单词, 类别, 词性+中文, 易记提示, 例句, 例句中文)
WORDS = [
    ('however', '连接与逻辑', 'adv. 然而、不过', '转折。比 but 正式，陈述观点时用',
     'However, the data tells a different story.', '然而，数据讲的是另一个故事。'),
    ('although', '连接与逻辑', 'conj. 虽然', '让步。前半句让一步，后半句才是重点',
     "Although it's cheap, it works well.", '虽然便宜，但很好用。'),
    ('therefore', '连接与逻辑', 'adv. 因此', '结论。前面给原因，后面给结论',
     'The sample was too small. Therefore, the result is unreliable.', '样本太小，因此结论不可靠。'),
    ('meanwhile', '连接与逻辑', 'adv. 与此同时', '两条线并行时用',
     'Prices went up. Meanwhile, wages stayed flat.', '物价涨了，与此同时工资没动。'),
    ('otherwise', '连接与逻辑', 'adv. 否则', '警告后果：前面是建议，后面是不照做的结果',
     "Write it down, otherwise you'll forget.", '写下来，否则你会忘。'),
    ('besides', '连接与逻辑', 'adv. 而且、再说', '追加一条理由，语气比 moreover 轻松',
     "I don't want to go. Besides, it's raining.", '我不想去。再说还下着雨。'),
    ('in fact', '连接与逻辑', '其实、事实上', '纠正对方的预期，比 actually 略书面',
     "It's not hard. In fact, it's quite simple.", '这不难。其实挺简单。'),
    ('as long as', '连接与逻辑', '只要', '提条件：条件满足就成立',
     "As long as you stay calm, you'll be fine.", '只要你保持冷静就没问题。'),
    ('unless', '连接与逻辑', '除非', '反向条件：除了这个情况，其他都不成立',
     "I won't go unless you come with me.", '除非你跟我一起，否则我不去。'),

    ('assume', '观点与讨论', 'v. 假定、想当然认为', '没证据就先认定。名词 assumption',
     "Don't assume it's true just because it's popular.", '别因为它流行就想当然认为它对。'),
    ('claim', '观点与讨论', 'v./n. 声称、主张', '带怀疑色彩：他说了，但不一定真',
     'The company claims the product is safe.', '公司声称这个产品是安全的。'),
    ('evidence', '观点与讨论', 'n. 证据', '比 proof 弱，科研用词。不可数，不加 s',
     "There's no evidence that it works.", '没有证据表明它有效。'),
    ('argue', '观点与讨论', 'v. 论证、主张', '不是吵架，是"提出理由支持某观点"',
     'He argues that the system is broken.', '他主张这个系统已经坏了。'),
    ('suggest', '观点与讨论', 'v. 表明、暗示', '数据/研究 suggest = 结果指向什么，不是"建议"',
     'The results suggest a link between the two.', '结果暗示两者之间存在关联。'),
    ('tend to', '观点与讨论', '倾向于', '描述统计规律，不绝对',
     'People tend to overestimate their own skills.', '人往往高估自己的技能。'),
    ('point out', '观点与讨论', '指出', '提醒对方没注意到的事，中性不冒犯',
     'She pointed out a mistake in my report.', '她指出了我报告里的一个错误。'),
    ('in my view', '观点与讨论', '在我看来', '亮明立场，比 I think 更有分量',
     'In my view, the risk is overstated.', '在我看来，风险被夸大了。'),
    ('make sense', '观点与讨论', '说得通、有道理', '最高频的口语判断词，听不懂就说它',
     "That doesn't make sense to me.", '这对我来说说不通。'),
    ('be worth', '观点与讨论', '值得', 'worth + 名词/动名词，后面不加 to',
     "It's worth reading twice.", '这值得读两遍。'),

    ('increase', '趋势与数据', 'v./n. 增加', '名词可数：an increase of 5%（涨了5%）',
     'Costs increased by 12 percent last year.', '去年成本上升了 12%。'),
    ('decline', '趋势与数据', 'v./n. 下降、衰退', 'decrease 的正式版；也指"婉拒"',
     'Sales declined for three quarters in a row.', '销售额连续三个季度下滑。'),
    ('significant', '趋势与数据', 'adj. 显著的、重要的', '统计学里 = 不是偶然；别乱表示"很大"',
     'The difference is statistically significant.', '这个差异在统计上显著。'),
    ('average', '趋势与数据', 'n./adj. 平均（的）', 'on average = 平均而言',
     'On average, users spend 40 minutes a day.', '平均而言，用户每天花 40 分钟。'),
    ('estimate', '趋势与数据', 'v./n. 估算', '核心词：不是精确值，是估出来',
     'We estimate the project will take six months.', '我们估计这个项目要六个月。'),
    ('account for', '趋势与数据', '占（比例）；解释', '两个意思都会遇到，靠上下文判断',
     'Labor accounts for half of the total cost.', '人工占总成本的一半。'),
    ('roughly', '趋势与数据', 'adv. 大约', '口语的"大约"，比 approximately 轻',
     'It costs roughly a thousand dollars.', '这大概要一千美元。'),
    ('sharp', '趋势与数据', 'adj. 急剧的（变化）', '形容曲线陡：a sharp rise 不是"尖的上升"',
     'There was a sharp drop in demand.', '需求出现了急剧下降。'),
    ('peak', '趋势与数据', 'n./v. 峰值、达到顶点', '曲线最高那一点；at its peak = 在顶峰',
     'Traffic peaks around eight in the evening.', '流量在晚上八点左右达到峰值。'),

    ('cause', '科普与科学', 'v./n. 导致；原因', '科学文章最常见因果词，比 lead to 直接',
     'Smoking causes lung cancer.', '吸烟导致肺癌。'),
    ('theory', '科普与科学', 'n. 理论', '科学里的 theory = 经过检验的解释框架，不是瞎猜',
     'Evolution is a scientific theory, not a guess.', '进化论是科学理论，不是瞎猜。'),
    ('hypothesis', '科普与科学', 'n. 假说', '还没验证的猜想，可以被实验推翻',
     'The experiment tested a simple hypothesis.', '这个实验检验了一个简单的假说。'),
    ('observe', '科普与科学', 'v. 观察、观测', '科研指观测；口语 = "我注意到"',
     'Researchers observed the same pattern in mice.', '研究人员在老鼠身上观察到同样的模式。'),
    ('measure', '科普与科学', 'v. 测量', 'measure 做名词是"措施"，别搞混',
     'We cannot measure what we do not define.', '定义不了的东西就测量不了。'),
    ('relationship', '科普与科学', 'n. 关系（统计上）', '相关不等于因果：correlation is not causation',
     'They found a relationship between sleep and memory.', '他们发现睡眠和记忆之间存在关联。'),
    ('reliable', '科普与科学', 'adj. 可靠的', '可重复得到同样的结果；反义 unreliable',
     "This method isn't reliable enough yet.", '这个方法还不够可靠。'),
    ('factor', '科普与科学', 'n. 因素', '影响结果的一个变量',
     'Cost is only one factor in the decision.', '成本只是决策中的一个因素。'),
    ('consequence', '科普与科学', 'n. 后果', '偏负面的"结果"，比 result 正式',
     'Few people thought about the long-term consequences.', '很少有人考虑长期后果。'),
    ('fundamental', '科普与科学', 'adj. 根本的、基础的', '比 basic 沉，指底层原理',
     'This is a fundamental misunderstanding.', '这是一个根本性的误解。'),

    ('frustrated', '情绪与态度', 'adj. 挫败的、憋气', '想做成但做不到的那个劲，学外语最需要这个词',
     'I got frustrated and gave up.', '我一沮丧就放弃了。'),
    ('overwhelmed', '情绪与态度', 'adj. 被淹没的、应付不过来', '信息量或任务压过了能力',
     "There's too much information. I feel overwhelmed.", '信息太多，我应付不过来。'),
    ('confident', '情绪与态度', 'adj. 有信心的', 'be confident about + 事；in + 人',
     "I'm not confident about my pronunciation.", '我对自己的发音没信心。'),
    ('awkward', '情绪与态度', 'adj. 尴尬的、别扭的', '不只是"尴尬"，也指"不顺手、不顺口"',
     'It felt awkward to speak in front of them.', '在他们面前讲话感觉很别扭。'),
    ('make progress', '情绪与态度', '有进步', 'progress 不可数，不说 a progress',
     "I'm making progress, just slowly.", '我在进步，只是慢。'),
    ('get used to', '情绪与态度', '习惯于', 'used to do = 过去常做；be used to doing = 习惯',
     "I'm getting used to it now.", '我现在慢慢习惯了。'),
    ('figure out', '情绪与态度', '弄明白、想通', '口语第一顺位的"搞清楚"',
     'I finally figured out how it works.', '我终于弄明白它是怎么运作的了。'),
    ('give up', '情绪与态度', '放弃', 'give up on + 人/事 = 对…不再抱希望',
     "Don't give up on it yet.", '先别放弃它。'),
    ('stick with', '情绪与态度', '坚持（不换）', 'stick with + 计划/选择，含"继续用同一个"',
     'Stick with one method for a month.', '一个方法坚持用一个月。'),

    ('available', '办事与沟通', 'adj. 可用的、有空的', '问人有没有空、问东西有没有货都用它',
     'Are you available tomorrow morning?', '你明天上午有空吗？'),
    ('arrange', '办事与沟通', 'v. 安排', '比 plan 具体，含"把各方协调好"',
     'Can you arrange a meeting for next week?', '你能安排下周开个会吗？'),
    ('confirm', '办事与沟通', 'v. 确认', '口头或书面核对一遍',
     'Could you confirm the time by email?', '你能邮件确认一下时间吗？'),
    ('cancel', '办事与沟通', 'v. 取消', '美式过去式 canceled，英式 cancelled，都看得懂',
     'I had to cancel the appointment.', '我不得不取消了预约。'),
    ('deadline', '办事与沟通', 'n. 截止时间', 'miss the deadline = 误期',
     "The deadline is Friday, so let's move.", '截止是周五，我们得快。'),
    ('remind', '办事与沟通', 'v. 提醒', 'remind sb of sth = 让某人想起某事',
     'Remind me to call him later.', '提醒我晚点给他打电话。'),
    ('mention', '办事与沟通', 'v. 提到', '轻描淡写地说到，不展开',
     'She mentioned something about a new project.', '她提到过一个新项目的事。'),
    ('attachment', '办事与沟通', 'n. 附件', '邮件里那个附件的正式说法',
     "I can't open the attachment you sent.", '你发的附件我打不开。'),
    ('follow up', '办事与沟通', '跟进', '问进展的通用动作，商务常用',
     "I'll follow up with them tomorrow.", '我明天跟他们跟进一下。'),
    ('in advance', '办事与沟通', '提前', '预订、准备类场景必用',
     'Please let me know in advance.', '请提前告诉我。'),
]


def build_words():
    out, missing = [], []
    for w, cat, pz, tip, ex, exzh in WORDS:
        k = _one(w)
        if not k:
            missing.append(w)
        out.append({
            'word': w, 'cat': cat, 'pos': pz, 'kk': k, 'tip': tip,
            'example': ex, 'example_zh': exzh, 'example_kk': kk_line(ex),
        })
    with open(os.path.join(DATA, 'words.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('词库 %d 词；音标缺失: %s' % (len(out), missing or '无'))


# ============ 表达库（原提示词第6条改造版）============
# (分类, 英文, 中文, 什么时候用, 语体)
PHRASES = [
    ('打招呼与开场', "How's it going?", '最近怎么样？', '熟人见面，比 How are you 自然得多', '非正式'),
    ('打招呼与开场', "What have you been up to?", '你最近在忙什么？', '好久没见，问对方最近在干什么', '非正式'),
    ('打招呼与开场', "Long time no see.", '好久不见。', '轻松场合，本来就是中式英语被英语吸收了', '非正式'),
    ('打招呼与开场', "Good to see you again.", '很高兴又见到你。', '第二次见面用，别再用 Nice to meet you', '中性'),
    ('打招呼与开场', "How do you do?", '初次见面，幸会。', '非常正式，现在少用；别答 I do fine', '正式'),

    ('填充词（说话时的缓冲）', "Well, ...", '嗯……这么说吧', '想争取半秒钟想词，最自然的开头', '非正式'),
    ('填充词（说话时的缓冲）', "You know, ...", '你知道吧，', '确认对方跟得上你的思路', '非正式'),
    ('填充词（说话时的缓冲）', "I mean, ...", '我是说，', '要修正上一句话时用', '非正式'),
    ('填充词（说话时的缓冲）', "Let me think.", '让我想想。', '想不出来就明说，比硬撑沉默好', '中性'),
    ('填充词（说话时的缓冲）', "How should I put it?", '这该怎么说呢？', '找不到合适说法时的万能出口', '中性'),

    ('争取时间与澄清', "Sorry, could you say that again?", '抱歉，你再说一遍好吗？', '没听清时的第一句话', '中性'),
    ('争取时间与澄清', "Could you speak a little slower?", '你能说慢一点吗？', '对方语速太快，直接讲', '中性'),
    ('争取时间与澄清', "What do you mean by ...?", '你说的……是什么意思？', '针对某个词追问，比 What 更精确', '中性'),
    ('争取时间与澄清', "Do you mean ... or ...?", '你是指……还是……？', '把两种理解摆出来让对方选', '中性'),
    ('争取时间与澄清', "Let me make sure I got that right.", '我确认一下我理解对了。', '复述前先说这句，显得专业', '中性'),

    ('询问与请求', "Could you do me a favor?", '能帮我个忙吗？', '开口请人帮忙的标准句', '中性'),
    ('询问与请求', "Would it be possible to ...?", '有可能……吗？', '礼貌度最高的请求句式', '正式'),
    ('询问与请求', "I was wondering if ...", '我在想是不是可以……', '把请求包一层，显得不唐突', '中性'),
    ('询问与请求', "Do you mind if I ...?", '我……你介意吗？', '注意：同意要答 No，不是 Yes', '中性'),
    ('询问与请求', "What would you suggest?", '你会建议怎么做？', '请对方给方案，比 What should I do 更尊重', '中性'),

    ('同意与不同意', "That makes sense.", '有道理。', '最常见的轻量同意', '非正式'),
    ('同意与不同意', "I see your point, but ...", '我明白你的意思，不过……', '先接住对方再反驳，不冒犯', '中性'),
    ('同意与不同意', "I'm not sure I agree.", '我不太同意。', '温和的反对，比 You are wrong 好得多', '中性'),
    ('同意与不同意', "That's a fair point.", '这话说得在理。', '承认对方说得对、自己保留意见时用', '中性'),
    ('同意与不同意', "Let's agree to disagree.", '各保留意见吧。', '争不出结果时体面收场', '中性'),

    ('结束与告别', "I'd better get going.", '我得走了。', '告别开场句，比 I must go 自然', '非正式'),
    ('结束与告别', "Let's catch up soon.", '改天再聊。', '客气收尾，不一定真约', '非正式'),
    ('结束与告别', "Thanks for your time.", '谢谢你抽时间。', '会议或请教结束时用', '正式'),
    ('结束与告别', "I'll be in touch.", '我会联系你。', '工作场合收尾，含"后面还有事"', '中性'),
    ('结束与告别', "Take care.", '保重。', '万能告别，性别年龄都不挑', '中性'),

    ('正式与非正式对照', "I would like to + 动词", '我想要……', '正式；口语直接说 I want to', '正式'),
    ('正式与非正式对照', "Could you please + 动词", '请你……好吗', '正式；口语用 Can you', '正式'),
    ('正式与非正式对照', "I'm afraid ...", '恐怕……', '礼貌的坏消息开场', '中性'),
    ('正式与非正式对照', "Just a heads-up, ...", '先提醒你一下，', '工作口语，提前告知风险或变化', '非正式'),
    ('正式与非正式对照', "At your earliest convenience", '你有空尽快', '邮件正式收尾；口语别这么说', '正式'),
]


def build_phrases():
    out = []
    for cat, en, zh, when, level in PHRASES:
        out.append({'cat': cat, 'en': en, 'zh': zh, 'when': when,
                    'kk': kk_line(en), 'levels': '语体：' + level})
    with open(os.path.join(DATA, 'phrases.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('表达库 %d 条' % len(out))


# ============ 场景库（原提示词第2条改造版）============
SCENES = [
    {
        'title': '① 初次见外国同行（会议上）',
        'setting': '场景：行业会议茶歇，对方是你没见过的参会者。目标：30 秒自我介绍 + 一个问题。',
        'lines': [
            ('你', "Hi, I'm Alex. I work in project coordination.",
             '嗨，我叫 Alex，做项目协调。', '自我介绍只给名字+领域，不用讲履历'),
            ('对方', 'Nice to meet you. What brings you here?',
             '很高兴认识你。你怎么会来这儿？', 'What brings you here = 你为什么来'),
            ('你', "I'm here for the AI session. I'm curious how it changes project planning.",
             '我来听 AI 那场。我很好奇它会怎么改变项目规划。', "I'm curious how... 是最安全的提问开场"),
            ('对方', 'Interesting. Most people are worried about jobs.',
             '有意思。多数人担心的是岗位。', '听到 most people 时可以顺着接'),
            ('你', "That's a fair point. But I think it's more about tools than jobs.",
             '这话在理。不过我觉得这更多是工具问题，不是岗位问题。', "That's a fair point + But 是你最该会的组合"),
            ('对方', "I see your point. It's hard to say at this stage.",
             '我明白你的意思。这个阶段很难说。', "It's hard to say = 说不准，收尾很自然"),
        ],
        'note': '这段只用了 3 个句型：I\'m curious how... / That\'s a fair point / I see your point。'
                '练到不用想就能说出来，比背 200 个词有用。'
    },
    {
        'title': '② 邮件 / 消息里追问进度',
        'setting': '场景：你发的东西对方两天没回，要问但又不能催得太硬。',
        'lines': [
            ('你', 'Hi, just following up on the report I sent on Monday.',
             '你好，跟进一下我周一流发出的那份报告。', 'just following up on 是标准礼貌催促'),
            ('对方', "Sorry, I've been swamped. I'll look at it today.",
             '抱歉，我一直忙不过来。我今天看。', 'swamped = 忙到被淹没，比 busy 更真实'),
            ('你', 'No worries. Let me know if anything is unclear.',
             '没事。有不明确的地方告诉我。', 'No worries. = 美式最常用的"没关系"'),
            ('对方', 'Will do. Is the deadline still Friday?',
             '好的。截止还是周五吗？', 'Will do = 我会的，口语高频'),
            ('你', 'Yes, but let me know in advance if you need more time.',
             '是，但如果需要更多时间，请提前告诉我。', 'in advance 让催变成商量'),
        ],
        'note': '商务沟通三句：just following up on / let me know if / let me know in advance。'
                '这三句能覆盖一半的工作线上沟通。'
    },
    {
        'title': '③ 听讲座没听懂，提问',
        'setting': '场景：英文讲座后有提问环节，你没完全听懂，想提问又怕显得蠢。',
        'lines': [
            ('你', 'Thanks for the talk. I have a quick question.',
             '谢谢你的讲座。我有个简短的问题。', 'a quick question 让对方放松，也给你留时间'),
            ('你', 'You mentioned the sample was small. How reliable are the results?',
             '你提到样本很小。这些结果的可靠性如何？', '先复述对方一句再提问，显得你听懂了'),
            ('讲者', "Good question. We're cautious about any strong claim.",
             '好问题。我们对任何强结论都保持谨慎。', 'cautious about = 对…保持谨慎'),
            ('你', 'So the finding is suggestive rather than conclusive?',
             '所以这个发现是提示性的，而不是定论？', 'suggestive / conclusive 是科普文章高频词'),
            ('讲者', "Exactly. It points to a pattern, but it's not proof.",
             '正是。它指向一种模式，但不是证据。', 'points to a pattern but not proof — 记整句'),
        ],
        'note': '提问万能结构：谢谢 → 复述对方一句 → 问一个具体点。'
                '不会的词就用 suggestive / conclusive / reliable 这类"程度词"绕过去。'
    },
    {
        'title': '④ 说英语卡住了怎么办',
        'setting': '场景：对方说得快、你不会那个词、或者一下没听懂。这场景练的是"撑住不慌"。',
        'lines': [
            ('你', "Sorry, I didn't catch that. Could you say it again?",
             '抱歉，我没听清。你再说一遍好吗？', "didn't catch that = 没听清，最常用"),
            ('你', "I don't know the word in English. It's like a tool for measuring.",
             '我不知道这个词英文怎么说。有点像……一个测量的工具。', '不会词就描述功能，对方会帮你补'),
            ('对方', 'You mean a gauge?',
             '你说的是 gauge（量规）吗？', '这是最好的学词时机，当场记住'),
            ('你', 'Yes, gauge. Thanks. So how do you use a gauge here?',
             '对，gauge。谢谢。那这里怎么用 gauge？', '重复一遍新词再继续，记忆才落得下'),
            ('你', 'Let me make sure I got that right. You said the cost doubled?',
             '我确认一下我理解对了。你说成本翻了一倍？', '不确定就复述，永远比装懂安全'),
        ],
        'note': "卡住的三个救命句：didn't catch that / I don't know the word in English / "
                'Let me make sure I got that right。这三句练熟了，你就不怕开口了。'
    },
    {
        'title': '⑤ 聊孩子读书 / 家庭教育（饭桌闲聊）',
        'setting': '场景：饭桌上聊到家庭，这是最容易卡住、也最容易拉近关系的部分。',
        'lines': [
            ('对方', 'Do you have kids?', '你有孩子吗？', '闲聊的标准入口'),
            ('你', "One son. He's in graduate school, studying math.",
             '一个儿子。他在读研，学数学。', 'in graduate school = 在读研究生'),
            ('对方', "That's impressive. Does he want to do a PhD?",
             '厉害。他想读博吗？', 'impressive 是这类场合的标配回应'),
            ('你', "He's thinking about it. He wants to do it in Europe.",
             '他在考虑。他想去欧洲读。', "He's thinking about it = 还在考虑，不把话说死"),
            ('对方', 'Europe is a good choice for that field.',
             '这个领域欧洲是不错的选择。', '寒暄时给个轻判断就够了'),
            ('你', "That's what we hear. He's working on the applications now.",
             '我们听到的也是这样。他现在在准备申请。', "That's what we hear = 我们听说的也是这样"),
        ],
        'note': "聊孩子只需要三个结构：One son / He's in ... / He's thinking about it。"
                '不用形容词堆，把事说清楚就够了。'
    },
]


def build_scenes():
    out = []
    for s in SCENES:
        lines = []
        for who, en, zh, tip in s['lines']:
            lines.append({'who': who, 'en': en, 'zh': zh, 'tip': tip, 'kk': kk_line(en)})
        out.append({'title': s['title'], 'setting': s['setting'],
                    'lines': lines, 'note': s['note']})
    with open(os.path.join(DATA, 'scenes.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('场景库 %d 个场景' % len(out))


if __name__ == '__main__':
    build_words()
    build_phrases()
    build_scenes()
