from pathlib import Path
from html import escape as e
import re, json, zipfile, base64
from lesson_labs import load_labs, variant
from reading import chapter_links, lab_view, reader, scenario
from pygments import highlight
from pygments.lexers import PythonLexer, BashLexer
from pygments.formatters import HtmlFormatter
W = Path(__file__).resolve().parent
OUT = W.parent
BASE = OUT/'experiments'
TINY = BASE/'lab_01.py'
SHA = '96de8920ad12d888fb5c1c8ab4a42065f4c2ed98'
REPO = 'https://github.com/jingyaogong/minimind'
BLOB = REPO+'/blob/'+SHA+'/'
PKG = 'minimind-labs.zip'
FILES = dict(tiny='lab_01.py', m='model/model_minimind.py', lora='model/model_lora.py', data='dataset/lm_dataset.py', tok='trainer/train_tokenizer.py', pre='trainer/train_pretrain.py', util='trainer/trainer_utils.py', sft='trainer/train_full_sft.py', tl='trainer/train_lora.py', kd='trainer/train_distillation.py', dpo='trainer/train_dpo.py', roll='trainer/rollout_engine.py', ppo='trainer/train_ppo.py', grpo='trainer/train_grpo.py', agent='trainer/train_agent.py', api='scripts/serve_openai_api.py', client='scripts/chat_api.py', tool='scripts/eval_toolcall.py', web='scripts/web_demo.py', convert='scripts/convert_model.py', eval='eval_llm.py')
sources = {k:(TINY if k=='tiny' else BASE/v).read_text() for k,v in FILES.items()}
lessons = []
chapter_text = (W/'lessons.txt').read_text()
for section in re.split(r'(?m)^# (?=\d{2} )', chapter_text)[1:]:
    head,*lines=section.strip().splitlines()
    number,title=head.split(' ',1)
    lesson=dict(n=int(number),title=title,refs=[],blocks=[])
    for line in filter(str.strip, lines):
        if line.startswith('@'):
            loc,heading,why=line[1:].split('｜', 2)
            key,rg=loc.split()
            lo,hi=map(int,rg.split('-'))
            assert 0<lo<=hi<=len(sources[key].splitlines()),loc
            lesson['refs'].append((key,lo,hi,heading,why,[]))
            continue
        key,val=line.split('｜',1)
        if key in ('读','验'):
            assert lesson['refs'], line
            lesson['refs'][-1][-1].append((key,val))
        elif key=='问题':
            lesson[key]=val
        else:
            lesson['blocks'].append((key,val))
    lessons.append(lesson)
labs = load_labs()
learning = {}
for path in sorted(W.glob('learning_*.json')):
    for key, value in json.loads(path.read_text()).items():
        if key in learning:
            raise ValueError(f'章节重复 {key}')
        learning[key] = value
runs = json.loads((W/'runs.json').read_text())
verified = {key: '\n'.join(row['text'] for row in item['original']) for key, item in runs.items()}
assert set(learning) == {f'{n:02}' for n in labs}
assert len(lessons)==len(labs)==len(verified)==24
assert [lesson['n'] for lesson in lessons]==list(range(1,25))
names={l['n']:l['title'] for l in lessons}
def link(url,title): return f'<a href="{e(url,quote=True)}">{e(title)}</a>'
def btn(url,title,primary=False): return f'<a class="btn {"primary" if primary else ""}" href="{e(url,quote=True)}">{e(title)}</a>'
def table(head,rows):
    return '<div class="table-scroll"><table><thead><tr>'+''.join('<th>'+i+'</th>' for i in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+i+'</td>' for i in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def pre(s,lang='python',start=None):
    # Keep source string and visual line numbers independent for clean copying.
    lexer=BashLexer() if lang=='bash' else PythonLexer()
    markup=highlight(s.rstrip('\n'),lexer,HtmlFormatter(nowrap=True)).rstrip('\n').split('\n')
    if start: markup=[f'<span class="ln" aria-hidden="true">{i}</span>'+v.rstrip() for i,v in enumerate(markup,start)]
    return '<pre class="src" tabindex="0"><code>'+'\n'.join(markup)+'</code></pre>'
def shell(s): return pre(s,'bash')
def page(id,content): return f'<section class="page" id="{id}" aria-label="{id}">{content}</section>'
def prose(value):
    return ''.join(f'<code>{e(part)}</code>' if i%2 else e(part)
                   for i,part in enumerate(value.split(chr(96))))

def render_theory(blocks, demonstration='', figure='', after_step=1):
    html=[]
    step=0
    i=0
    while i<len(blocks):
        kind, value=blocks[i]
        i+=1
        if kind=='步':
            if step:
                html.append('</section>')
                if step == after_step:
                    html.append(figure)
            step+=1
            html.append(f'<section class="lesson-step"><h3><span class="step-number">{step:02}</span>{prose(value)}</h3>')
        elif kind=='文':
            html.append(f'<p>{prose(value)}</p>')
        elif kind=='例':
            html.append(f'<div class="worked-example">{prose(value)}</div>')
        elif kind=='表':
            headings=list(map(prose,value.split(' / ')))
            rows=[]
            while i<len(blocks) and blocks[i][0]=='行':
                rows.append(list(map(prose,blocks[i][1].split(' / '))))
                i+=1
            assert rows and all(len(row)==len(headings) for row in rows),value
            html.append(table(headings,rows))
        elif kind=='问':
            assert i<len(blocks) and blocks[i][0]=='答', value
            answer=blocks[i][1]
            i+=1
            html.append(f'<details class="checkpoint"><summary>{prose(value)}</summary><p>{prose(answer)}</p></details>')
        elif kind=='演':
            html.append(demonstration)
        elif kind=='实验':
            html.append(f'<div class="lesson-task"><h4>动手试一次</h4><p>{prose(value)}</p></div>')
        elif kind=='接':
            html.append(f'<p class="lesson-bridge">{prose(value)}</p>')
        else:
            raise ValueError(f'未知教学内容类型 {kind}')
    if step:
        html.append('</section>')
    return ''.join(html)
def tog(n,part): return '<div class="tog">'+''.join(f'<a class="{"on" if p==part else ""}" href="#{p}{n:02}">{t}</a>' for p,t in [('t','理论教学'),('c','代码精读')])+'</div>'
def pager(n,p):
    return '<nav class="pager" aria-label="翻页">'+(link(f'#{p}{n-1:02}','← '+names[n-1]) if n>1 else link('#home','← 全书导读'))+(link(f'#{p}{n+1:02}',names[n+1]+' →') if n<24 else link('#route','十天学习路线 →'))+'</nav>'
def cap(txt): return '<div class="meta">'+e(txt)+'</div>'
groups={1:'模型怎么猜下一个词',4:'进到模型里面看',11:'怎样把模型训练好',16:'怎样从反馈继续学',22:'怎样验证和使用模型'}
def scriptname(n):return f'lab_{n:02}.py'
readme=f"""MiniMind 逐章实验
对应官方提交 {SHA}
源码来源 {REPO}（Apache-2.0，许可见 LICENSE）。model、dataset、trainer、scripts、eval_llm.py 以及 requirements.txt 为该提交文件，仅含代码与分词配置。lab_01.py 来自原学习用极简脚本。lab_02 至 lab_24 为本教材编写。

解压后进入含有 lab_01.py 的 minimind-labs 目录。
python3 -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.13.0 transformers==4.57.6
python lab_01.py
python lab_10.py
python lab_24.py

上述版本为本教材实测的 macOS CPU 环境（Python 3.13）。如已有兼容的 PyTorch，基础实验可直接运行。02、10、24 需要本包内 model/ 和 Transformers。逐章运行 python lab_XX.py，对照运行 python lab_XX_changed.py。每章两个脚本都可以从本目录直接启动。运行完整上游训练脚本另需上游的 requirements、数据和相应权重。实测输出见 实测输出.txt，数值可能因平台不同有微小差异。
"""
with zipfile.ZipFile(OUT/PKG,'w',zipfile.ZIP_DEFLATED) as z:
    prefix='minimind-labs/'
    for path in sorted(BASE.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts and path != TINY and (path.suffix in ['.py','.json'] or path.name in ['requirements.txt','LICENSE']):
            z.write(path,prefix+path.relative_to(BASE).as_posix())
    for n,(_,code) in labs.items():
        z.writestr(prefix+scriptname(n),code.rstrip()+'\n')
        z.writestr(prefix+f'lab_{n:02}_changed.py', variant(n,code)[1])
    z.writestr(prefix+'对照实验的改动与输出.txt', '\n\n'.join(
        f'{n:02}  {variant(n,code)[0]}\npython lab_{n:02}_changed.py\n' +
        '\n'.join(f'L{line}  {reason}\n  {before.strip()}\n→ {after.strip()}' for line,before,after,reason in variant(n,code)[2]) +
        '\n实测输出\n' + '\n'.join(row['text'] for row in runs[str(n)]['changed'])
        for n,(_,code) in labs.items()))
    z.writestr(prefix+'使用说明.txt',readme)
    z.writestr(prefix+'实测输出.txt','\n\n'.join(f'{i:02}  {names[i]}\n{verified[str(i)]}' for i in range(1,25)))
# Embedded package keeps the HTML portable when the file is moved on its own.
payload=base64.b64encode((OUT/PKG).read_bytes()).decode()
download=f'<a class="btn primary" download="{PKG}" href="data:application/zip;base64,{payload}">下载逐章 Python 实验包 ↓</a>'
nav=''
for l in lessons:
    n=l['n']
    if n in groups: nav+=f'<div class="group" data-group="{n}">{groups[n]}</div>'
    nav+=f'<a href="#t{n:02}" data-n="{n:02}"><span class="num">{n:02}</span><span>{e(names[n])}</span></a>'
contents='<ol class="chapters">'+''.join(f'<li><span class="num">{n:02}</span>{link(f"#t{n:02}",names[n])}{link(f"#c{n:02}","读代码 ↗")}</li>' for n in names)+'</ol>'
home=cap('MINIMIND-3 中文学习手册')+'<header class="hero"><h1>MiniMind<br>从原理到源码</h1><p class="lead">如果只给模型「我喜欢吃」，它会怎么接着写？这本书从这一道题开始。先自己猜一次，再去代码里找模型做了什么。</p>'+btn('#t01','开始第一课 →',True)+btn('#c01','先看第一课代码')+'</header>'
home+='<h3>前三课只做三件事</h3><ol class="start-route"><li>'+link('#t01','先猜下一个词')+'。弄清楚模型看到了哪一段，答案来自哪里。</li><li>'+link('#t02','把一句话换成编号')+'。用真正的 MiniMind 词表编码「苹果」。</li><li>'+link('#t03','圈出需要算分的位置')+'。把短句补齐，想清楚为什么补出来的空格不计分。</li></ol>'
home+='<div class="cards"><a class="card" href="#t01"><b>理论教学</b><span>一小步一小步推，遇到问题先想，再展开答案。</span></a><a class="card" href="#c01"><b>代码精读</b><span>代码与中文行注并排。可以先改一个参数看输出，再从输出跳回写出它的代码。</span></a></div>'
home+='<details><summary>这些内容是怎样来的？</summary><p>MiniMind 的代码来自官方仓库固定提交 <code>96de892</code>。代码页把对应文件和行号标为「官方源码」。第一课用能单独运行的极简脚本起步，代码页同时标为「教学脚本」，随后找到相同动作在官方实现中的位置。填空例子、讲解顺序和自测由教材编写。章节编号也是教材自己的学习顺序。</p></details>'
home+='<p>'+link('#run','实验包与运行说明')+'　·　'+link('#route','十天学习路线')+'　·　'+link('#sources','官方章节与文件索引')+'</p><h3>全部章节</h3>'+contents
pages=[page('home',home)]
lab_reads=[
'输入有 12 个位置，损失监督 10 个配对。生成的 [4,5,6] 来自训练过的前缀；换一个未见前缀，重新观察。',
'“苹果”在固定词表里是一个 token，MiniMind 被拆成五个。将两种模式的最后几个字符逐字比较，可找到开放与闭合的思考前缀。',
'数一数列表里目标非 −100 的配对。ID=2 是有效结束目标；0 所在的列是 PAD。',
'两个位置方向相同、模长相差十倍，归一化后几乎相等。改一个位置不会改变另一个位置的统计量。',
'最后一个 value 从 8 改成 80，位置 0 与 1 的读出保持 2、3.5。用严格上三角定位造成这种不变性的行。',
'投影前后的头轴排列不同。输出的八项头序能直接检验 8 个 Q 头到底与哪 4 组 KV 配对。',
'共同平移十步后，两次点积相同。只移动 q 再跑一次，比较相对位移不同时的结果。',
'gate 与 up 同宽，残差回到输入宽度。若修改其中一个投影宽度，先指出将在哪个运算发生形状错误。',
'前向读到恰好 1，但 router logits 上仍有非零梯度。把 w 换成 p/p 再运行，断言会揭示区别。',
'三次新增 token 后，缓存时间轴依次为 4、5、6，头数一直为 2。误差在 1e−5 的判据内，说明两条路径在这个配置和输入上数值一致。',
'第二行 logits 的三个梯度全为零。第一行正确类别的梯度为负，用梯度下降更新会提高它的分数。',
'两个微批的梯度累积等于整批的 15。交换成不同大小的微批后，为维持等价要按各自样本数或有效 token 数加权。',
'逐个读四对有效输出。两次都是从 A 所在位置预测首个回答词，从回答词位置预测 EOS。',
'把 sBA 合并到 W 前后只存在浮点误差。把 B@A 改成 A@B，矩阵维度本身便能揭示方向错误。',
'两种学生的最可能类别相同。交换余下类别的分数，KD 仍能感受到差异。',
'改变优劣顺序，损失由 0.3133 变为 1.3133。试把策略改成参考值，应得到 ln 2。',
'首个回答动作在原序列索引 P，却读取第 P−1 行 logits。调 P 时要同步调整回答起点与 gather 范围。',
'将 λ 从 0.9 改为 0，末端奖励不再通过 GAE 残差传到前一步。可自行加入非零 V 检查 TD 误差的贡献。',
'当前概率比为 1.5、上界为 1.2，正优势样本在两个目标上的梯度显著不同。保留相同旧概率，尝试负优势并重新计算判据。',
'轨迹里 26 首先属于 tool 角色。删去这条消息，下一轮模型就没有观察证据；把参数改成字符串会触发参数检查。',
'四个位置只有环境位置的直接 loss 梯度为零。实验检查动作归属；真实模型中后续动作仍通过上下文读取该观察。',
'将有效计数与批平均配对后得到 1.8。可加入第三个很短的 batch，比较按批平均和按 token 平均的区别。',
'这里仅模拟 FP16 权重存储的舍入。输出形状保持不变但数值已变；固定样本的 top-1 是否变化还取决于前两名的间隔。',
'两次训练都更新了 q_proj；Dense 的辅助损失为零，MoE 在这次训练中出现非零辅助损失。这里的 batch 和随机初始化专门用来追踪梯度。']
assert len(lab_reads)==24
calc='<div class="panel tinted"><h4>用 GQA 头数计算 KV 缓存</h4><div class="control"><label>KV 头数<select id="kvheads"><option>1</option><option selected>4</option><option>8</option></select></label><label>同时处理的序列<select id="batch"><option>1</option><option>2</option><option>4</option><option>8</option></select></label><label>每条序列长度<select id="length"><option>512</option><option selected>2048</option><option>4096</option><option>8192</option></select></label></div><output class="meter" id="kvout" aria-live="polite">24 MiB</output><p class="desc">K 与 V × 8 层 × B × T × Hkv × 96 通道 × 2 字节，除以 2²⁰ 得 MiB。</p></div>'
mask='<div class="panel tinted"><h4>移动预测位置，观察可见前缀</h4><label>输入位置 t（从 0 开始） <input type="range" id="position" min="0" max="5" value="0"></label><p id="maskout" aria-live="polite">读到 [1]，位置 0 的 logits 预测 2。</p><p class="desc">固定序列 [1,2,3,4,5,6]。最后位置没有附加 EOS 或接续片段。</p></div>'
guess_tokens=('我','喜欢','吃','苹果')
guess_buttons=''.join(f'<button type="button" data-guess="{i}" aria-pressed="{str(i==2).lower()}">{word}</button>'
                      for i,word in enumerate(guess_tokens))
guess=(
    '<div class="panel guess"><h4>像揭纸一样，每次读到一个新位置</h4>'
    '<p class="desc">点一个词，看看模型现在读到了哪里，这道题的答案是什么。</p>'
    f'<div class="guess-buttons" aria-label="选择读到的最后一个词">{guess_buttons}</div>'
    '<p id="guess-result" aria-live="polite">读到「我 喜欢 吃」。下一格的正确答案是「苹果」。</p></div>'
)
for l in lessons:
    n=l['n'];title=l['title']; num=f'{n:02}';refs=l['refs']
    t=cap(f'第一部分  /  第 {num} 章')+f'<h2>{e(title)}</h2>'+tog(n,'t')+f'<div class="callout"><p class="lead">{e(l["问题"])}</p></div>'
    item = learning[num]
    figure = scenario(n, item)
    t+=chapter_links(num)
    t+=render_theory(l['blocks'], guess if n==1 else '', figure, 3 if n==1 else 1)
    if n==6:t+=calc
    if n==11:t+=mask
    t+=btn('#c'+num,'看这一课在代码里怎么写 →',True)+pager(n,'t')
    c=cap(f'第二部分  /  第 {num} 章')+f'<h2>{e(title)}</h2>'+tog(n,'c')+f'<div class="callout"><p><b>阅读任务</b>　{e(l["问题"])}</p></div>'
    c+=chapter_links(num)
    if n==1:
        c+='<p>想看程序做了什么，先点「运行和对照实验」。想读懂两条训练样本怎样进模型，就从下面的 <code>main()</code> 开始。点灰色行号能标出正在读的那一行。</p>'
    for index,(key,lo,hi,st,why,notes) in enumerate(refs,1):
        code='\n'.join(sources[key].splitlines()[lo-1:hi])
        source_type='教学脚本' if key=='tiny' else '官方源码'
        info=f'{FILES[key]} · L{lo}–{hi}'
        if key!='tiny':
            info=link(BLOB+FILES[key]+f'#L{lo}-L{hi}',info+' ↗')
        chapter_start = f' id="c{num}-read"' if index == 1 else ''
        c+=f'<section class="block source-block"{chapter_start}><h3><span class="step-number">{index:02}</span>{prose(st)}</h3><p>{prose(why)}</p>'
        c+=f'<div class="actions"><span class="file"><span class="code-origin">{source_type}</span>{info}</span></div>'
        c+=reader(code,lo,f'c{num}-src-{index}',item['notes'],key)
        readings=[v for k,v in notes if k=='读']
        checks=[v for k,v in notes if k=='验']
        if readings:
            c+='<ol class="line-guide">'+''.join(f'<li>{prose(value)}</li>' for value in readings)+'</ol>'
        c+=''.join(f'<p class="line-check"><strong>自己核对</strong>　{prose(value)}</p>' for value in checks)
        c+='</section>'
    env='需要实验包中的 model/ 和 Transformers' if n in (2,10,24) else ('只需 Python 标准库' if n in (13,18,20,22) else '需要 PyTorch，可用 CPU')
    change_title, changed, edits = variant(n,labs[n][1])
    c+=lab_view(n,labs[n],(change_title,changed),edits,runs[str(n)],item,env,lab_reads[n-1])
    c+=btn('#t'+num,'回看本章设计与自测')+pager(n,'c')
    pages.extend([page('t'+num,t),page('c'+num,c)])
run=cap('实践指南')+'<h2>实验包与运行说明</h2><p class="lead">每章有两份可以独立运行的 Python 脚本。先跑原版，再跑文件名带 _changed 的对照版，核对改动会让哪些输出发生变化。第一次先跑第 01 章，接着用第 02、03 章看词表和标签。读到缓存时，再跑第 10 章的官方模型对照。</p>'+download
run+='<h3>在 Mac 上运行</h3><p>解压后在终端进入含有 lab_01.py 的 minimind-labs 目录。下列命令建立独立环境。练习首次安装依赖需要网络；安装后，24 个练习都可以在 CPU 上离线运行。02、10、24 会读取包内官方文件。这里的容量和张量尺寸仅为教学设置。</p>'
run+=shell('cd minimind-labs\npython3 -m venv .venv\nsource .venv/bin/activate\npython -m pip install torch==2.13.0 transformers==4.57.6\npython lab_01.py\npython lab_01_changed.py\npython lab_02.py\npython lab_03.py')
run+='<p>实测使用 macOS、Python 3.13、Torch 2.13.0、Transformers 4.57.6。02 使用官方词表；10、24 直接实例化官方类并随机初始化。其余章节用教学规模演示公式或行为。浮点误差可能因系统版本而异，请优先看断言和相对变化。</p>'
run+='<h3>从练习切换到上游训练</h3><p>压缩包保留了原版目录布局。完整训练需要另配上游依赖和硬件，并将所需 JSONL 放入 dataset/。权重加载要匹配隐藏宽度、层数及 Dense/MoE。下面是源码入口及先决条件；这些命令是供你复现的路线，本书的实测范围是各章小实验。</p>'
run+=table(['从哪里启动','准备什么','运行后检查什么'],[
('trainer/train_tokenizer.py','在 trainer/ 运行，准备 sft_t2t_mini.jsonl；默认保存到 model_learn_tokenizer/。','比较字节往返和特殊 ID。配套实验直接用仓库 model/。'),
('trainer/train_pretrain.py','text 格式预训练数据，从随机权重或指定初始化开始。','out/pretrain_768.pth；看有效 token、留出 CE 和学习率。'),
('trainer/train_full_sft.py','预训练权重与 sft_t2t_mini.jsonl；构造 conversations。','out/full_sft_768.pth；核对回答 span 与结束 token。'),
('trainer/train_lora.py','匹配的 SFT 基座、领域 SFT 数据；核对 rank 和目标层。','记录 adapter 路径、基座版本和实际可训练参数量。'),
('trainer/train_distillation.py','兼容词表的学生、教师权重；分别配置 from_student_weight 和 from_teacher_weight、各自架构。','同时看 CE、KD 和留出集；确认教师没有更新。'),
('trainer/train_dpo.py','同题的 chosen/rejected 对，默认从 full_sft 加载同源参考。','比较留出集偏好胜率、长度和 margin。'),
('trainer/train_ppo.py','rlaif.jsonl、基座、可加载的 reward_model_path；核对 actor/critic/ref。','记录回报与价值损失、近似 KL 和参考 KL。'),
('trainer/train_grpo.py','同题多答、奖励模型与 SFT 基座。显式传 --loss_type grpo 或 cispo；本提交默认 cispo。','看组内同分率、裁剪和独立任务质量。'),
('trainer/train_agent.py','agent_rl.jsonl（含 gt、工具、对话），核对奖励模型路径及 rollout_engine。','打印每轮动作、真实观察、策略 mask 与奖励分项。'),
('根目录 eval_llm.py；scripts/ 下的服务端与 WebUI','原生 .pth 或转换完成的 Transformers 权重目录；准备同一词表、聊天模板。','用固定 input_ids 做数值对照，然后测协议和延迟。')])
run+='<details><summary>两阶段训练的最短命令顺序</summary><p>从上游项目或包内根目录开始，在另行准备的上游训练环境中执行。使用默认维度和权重前缀。预训练与 SFT 分别读取自己的 JSONL。根目录运行评估，trainer/ 运行训练脚本，二者的默认相对路径不同。</p>'+shell('cd trainer\npython train_pretrain.py --data_path ../dataset/pretrain_t2t_mini.jsonl\npython train_full_sft.py --from_weight pretrain --data_path ../dataset/sft_t2t_mini.jsonl\ncd ..\npython eval_llm.py --weight full_sft --max_new_tokens 128')+'<p>从新进程续训同一阶段用 --from_resume 1；切换阶段用 --from_weight 载入上一步权重。开新实验时使用不同的输出前缀，便于保留同一基线。</p></details>'
run+='<p>'+link(BLOB+'requirements.txt','完整训练依赖')+'　·　'+link('https://www.modelscope.cn/datasets/gongjy/minimind_dataset/files','上游数据文件')+'　·　'+link(BLOB+'README.md#-快速开始','上游快速开始')+'</p>'
pages.append(page('run',run))
route=cap('学习路线')+'<h2>十天怎样学完这本书</h2><p class="lead">每天先读理论，再合上解释画一次数据流，最后改动一处代码验证预测。一天结束时保留一件能重新运行或亲口说明的产物。</p>'
days=[
('跑通数据流',[1,2,3],'把两条六 token 样本画成输入、预测、标签三列。用真实词表编码一句中文和一个工具标记，记录 ID 与解码文本。'),
('重写注意力',[4,5,6],'写出 Q/K/V 的 shape 和头序。改未来一个 token，验证以前位置不变，再用 4 组 KV 对齐 8 个 Q 头。'),
('接上官方 Block',[7,8,9],'手算二维旋转，画两次残差；列出 Dense/MoE 的前向差异。用 top-1 直通练习解释为什么路由器仍有梯度。'),
('检查训练和推理的时间轴',[10,11],'提交一张逐位置缓存误差表和一张标签表。能指出 KV 的存储头数，以及 EOS 在训练目标中的位置。'),
('完成一次优化更新',[12,13,24],'比较大批与梯度累积，打印多轮 SFT 的有效回答位置。运行官方小尺寸 Dense/MoE 各一步并找到实际改变的 q_proj。'),
('理解轻量适配与迁移',[14,15,16],'验证 LoRA 合并前后误差、相同教师学生时的 KL；交换一对 chosen/rejected，解释损失变化。'),
('追一条在线轨迹',[17,18],'列出每个动作、old/current/ref logprob 的来源，手算两步 GAE。把近似 KL 与 reference KL 分开解释。'),
('检验组内强化学习',[19,20],'手算同题四答的优势，在截断区域比较两种梯度。用合法和错误参数各跑一次调用，区分解析、执行、回答。'),
('理解 Agentic RL 的轨迹',[21,22],'手标一条含工具观察的轨迹。选另一个 Agentic RL 实现，找出其动作、观察与奖励边界，并写下两个实现的对应关系。'),
('做一次可复查的项目讲解',[23,24],'用固定输入验证一个对照实验，保留命令、版本和结果。准备 90 秒主线，随后解释一次漏标、缓存错位或训练指标误读如何被发现。')]
route+=table(['天','章节','当天的交付物'],[(f'{i} · {name}','、'.join(link(f'#t{n:02}',f'{n:02}') for n in ns),task) for i,(name,ns,task) in enumerate(days,1)])
route+='<h3>闭卷串讲</h3><p>从“收到一个用户问题”起笔，不看目录写出六个节点：模板化、编码、prefill、采样、工具观察、再生成。然后倒过来回答：哪几个位置作为 SFT 标签？在线训练的每个动作从哪一行 logits 取概率？为什么工具结果仍要进入上下文？每出现一次含糊回答，就回到对应张量的形状或源码行。</p>'
pages.append(page('route',route))
src=cap('版本与出处')+'<h2>官方章节与文件索引</h2><p>教材覆盖 MiniMind-3 文本主仓库的技术主线。源码行号固定到 2026-11-26 的提交 <code>'+SHA+'</code>。章节按概念依赖重排；同一份注意力代码会从形状、位置和缓存三个角度重复阅读。极简入门脚本作为独立的教学示例。</p>'
src+=table(['官方 README 的技术主题','本书对应内容'],[(link(BLOB+'README.md#L245-L399','快速开始与推理、训练'), '01、10、12–13、23；运行说明列出工作目录与文件。'),(link(BLOB+'README.md#L400-L584','分词、预训练、SFT、RL 数据'), '02–03、13、16–17、21。'),(link(BLOB+'README.md#L585-L644','模型结构与配置'), '04–10；01 与 24 提供首尾相连的整模型练习。'),(link(BLOB+'README.md#L645-L919','训练开销、预训练、SFT、蒸馏、LoRA、工具与思考'), '10、12–15、20、22。'),(link(BLOB+'README.md#L920-L1345','DPO、PPO、GRPO、CISPO、Agentic RL、模型权重'), '16–21；配套权重与配置见运行说明。'),(link(BLOB+'README.md#L1347-L1657','主观评估、模型对比、长度外推、客观评测'), '07、10、22。'),(link(BLOB+'README.md#L1659-L1928','转换、API 与推理生态'), '23。第三方框架部署步骤可按对应官方章节继续复现。')])
src+='<h3>源码在哪里</h3><p>压缩包收录下表所有上游 Python 文件的完整版本。网页中的每段选读代码带原始行号，可离线阅读；右侧文件名可打开固定提交全文。</p>'
rows=[]
for key,fn in FILES.items():
    ns=[l['n'] for l in lessons if any(ref[0]==key for ref in l['refs'])]
    rows.append((link(BLOB+fn,fn) if key!='tiny' else '原极简教学脚本（包内 lab_01.py）','、'.join(link(f'#c{n:02}',f'{n:02}') for n in ns)))
src+=table(['文件','代码精读章节'],rows)
src+='<h3>带着问题继续读</h3>'+table(['要深入的设计','可以验证的问题','第一手资料'],[
('RoPE 与分组查询','共同平移为什么不改变内积？减少 KV 头如何影响性能与质量？',link('https://arxiv.org/abs/2104.09864','RoFormer')+' / '+link('https://arxiv.org/abs/2305.13245','GQA')),
('低秩微调与偏好','为什么低秩更新能近似一部分任务更新？如何从偏好数据直接学习？',link('https://arxiv.org/abs/2106.09685','LoRA')+' / '+link('https://arxiv.org/abs/2305.18290','DPO')),
('在线更新','怎样限制策略移动？组内比较如何替代价值模型？CISPO 改了哪条梯度路径？',link('https://arxiv.org/abs/1707.06347','PPO')+' / '+link('https://arxiv.org/abs/2402.03300','DeepSeekMath')+' / '+link('https://arxiv.org/abs/2506.13585','MiniMax-M1')),
('其他架构','换成线性注意力会如何表示历史？改为扩散生成后，因果掩码和解码顺序怎样变化？',link(REPO+'/discussions/704','线性注意力扩展')+' / '+link(REPO+'/discussions/618','扩散模型扩展')),
('多模态','图像或音频从哪里变成语言模型能消费的表示？输入序列与损失掩码怎样改变？',link('https://github.com/jingyaogong/minimind-v','MiniMind-V')+' / '+link(BLOB+'README.md','主仓库扩展入口'))])
src+='<details><summary>上游源码许可 · Apache License 2.0</summary><p>官方代码与随附资源来自 jingyaogong/minimind。本书为选读代码增加了行号、语法配色和中文讲解，完整上游文件见实验包。以下为该版本所附许可证。</p><pre class="output">'+e((BASE/'LICENSE').read_text())+'</pre></details>'
pages.append(page('sources',src))
style=(W/'book.css').read_text()
js=(W/'book.js').read_text()+'\n'+(W/'demos.js').read_text()
out='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light"><title>MiniMind 从原理到源码 · 开源学习版</title><style>'''+style+'''</style></head><body><a class="skip" href="#main">跳到正文</a><div class="shell"><aside class="sidebar"><button type="button" class="mnav quiet" aria-expanded="false" aria-controls="sidebody">章节目录</button><a class="brand" href="#home">MiniMind<small>源码学习手册</small></a><div class="sidebody" id="sidebody"><div class="tools"><a href="#home">导读</a><a href="#run">实验包</a><a href="#route">路线</a><a href="#sources">索引</a></div><label><input class="find" id="search" type="search" placeholder="搜索章节或关键词" aria-label="搜索章节或关键词"></label><nav class="toc" aria-label="章节目录">'''+nav+'''</nav><small id="empty" hidden>没有匹配章节。</small></div></aside><main class="workspace" id="main" tabindex="-1"><div class="reader"><div class="topline"><a href="#home">MiniMind / 学习手册</a><span id="crumb">全书导读</span></div>'''+''.join(pages)+'''<div class="foot">MiniMind-3 · 基于官方固定提交 96de892 · 开源学习版</div></div></main></div><script>'''+js+'''</script></body></html>'''
(OUT/'index.html').write_text(out)
print(len(lessons),'chapters',sum(len(l['refs']) for l in lessons),'source excerpts,',len(out),'characters')
