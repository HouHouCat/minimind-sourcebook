"""Build each exercise from its teaching script and one controlled change."""
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
EXPERIMENTS = SOURCE.parent / 'experiments'

# Each replacement occupies one line so source links stay comparable.
CHANGES = {
    1: ('只续写一个编号', [
        ('num_new_tokens=3', 'num_new_tokens=1', '循环次数变成 1，提示仍为 [1, 2, 3]。')]),
    2: ('再编码一次「苹果苹果」', [
        ('"写一段 Python。"]', '"写一段 Python。", "苹果苹果"]', '把新词串也交给同一个分词器。')]),
    3: ('给短句增加一个有效词', [
        ('11, 12, 2, 0, 0', '11, 12, 13, 2, 0', '把 13 放到结束符 2 之前，只剩一格补齐。'),
        ('pairs) == 3', 'pairs) == 4', '新句能提出四道有答案的题，检查值也应跟着改。')]),
    4: ('调换第一个向量的两个分量', [
        ('[3., 4.]', '[4., 3.]', '向量长度相同，但两个分量的方向变了。')]),
    5: ('把末项从 8 改到 14', [
        ('values[-1] = 80', 'values[-1] = 14', '第三个位置的新读出应为 (2+5+14)/3，前两个位置仍看不到末项。')]),
    6: ('一次只处理一条序列', [
        ('= 2, 6, 8, 4, 96', '= 1, 6, 8, 4, 96', '只改批量 B，查询头与 KV 头的配对照旧。')]),
    7: ('只把第二支箭头多移一格', [
        ('rotate(k, 15)', 'rotate(k, 16)', '左边位置依旧是 12，右边现在离它四格。'),
        ('相对位移均为 3', '相对位移分别为 3 和 4', '让打印标签对应两次实际距离。'),
        ('assert torch.allclose(first, shifted)', 'assert not torch.allclose(first, shifted)', '相对距离不同，检查这组向量的点积确实不同。')]),
    8: ('将每句长度减半', [
        ('torch.randn(2, 6, 32)', 'torch.randn(2, 3, 32)', '时间轴从 6 格变成 3 格，特征宽度保持 32。')]),
    9: ('把最大分数移到第一个专家', [
        ('[1., 2., 3., 4.]', '[4., 3., 2., 1.]', '调换专家分数的次序，查看反向传播到哪一项的梯度为正。')]),
    10: ('先缓存四个 token', [
        ('ids[:, :3]', 'ids[:, :4]', '第一次整段读入四个编号。'),
        ('range(3, ids.shape[1])', 'range(4, ids.shape[1])', '单步比较从下标 4 接着走，避免同一词被读两次。')]),
    11: ('改成只给第二个位置评分', [
        ('[2, -100]', '[-100, 2]', '把忽略标记移动到第一行。'),
        ('-z[0].log_softmax', '-z[1].log_softmax', '手算时也选中现在有标签的第二行。'),
        ('z.grad[1].abs()', 'z.grad[0].abs()', '核对第一行三个候选的梯度都为零。')]),
    12: ('拆成四个大小相等的微批', [
        ('x.chunk(2)', 'x.chunk(4)', '四个样本每批只取一个。'),
        ('.mean()/2', '.mean()/4', '每次反传只占总梯度的四分之一。')]),
    13: ('给第二轮回答多写一个词', [
        ('"答2", "EOS"]', '"答2", "答2续", "EOS"]', '回答现在需要再接一个词才能预测结束符。'),
        ('len(pairs) == 4', 'len(pairs) == 5', '多出的词带来一对新的监督样本。')]),
    14: ('关掉 LoRA 支路', [
        ('scale = 0.5', 'scale = 0.0', '支路贡献为零，两种写法都只计算基座的输出。')]),
    15: ('把蒸馏温度降到 1', [
        ('T = 2.', 'T = 1.', '改变概率分布的软硬程度，并改变公式前的温度平方乘数。')]),
    16: ('让策略和参考模型打同样的分', [
        ('good = pair_loss(-2, -5, -3, -4)', 'good = pair_loss(-3, -4, -3, -4)', '第一组的相对优势为零，损失应为 ln 2。')]),
    17: ('让提示多占一个 token', [
        ('P = 3', 'P = 4', '前四个编号都算提示，留给回答的动作只剩两个。')]),
    18: ('关闭跨步传递', [
        ('1., 0.9', '1., 0.', 'λ 设为 0，后一动作的好结果无法沿这条递推传给前一步。'),
        ('adv == [0.9, 1.]', 'adv == [0., 1.]', '末步奖励仍为 1，前一步只看自己的差分。')]),
    19: ('把概率比放回裁剪范围', [
        ('math.log(1.5)', 'math.log(1.1)', '把新旧策略的概率比设为 1.1，落在两个阈值之间。'),
        ('abs(g.item()) < 1e-6 and abs(c.item()+1.2)', 'abs(g.item()+1.1) < 1e-6 and abs(c.item()+1.1)', '检查这一点上两种方法的梯度都约为负 1.1。')]),
    20: ('把工具的参数改成 7', [
        ('"n":13', '"n":7', '让 double 实际计算 2 乘以 7。'),
        ('== "26"', '== "14"', '最后的工具消息应带回字符串 14。')]),
    21: ('故意给环境返回值也算梯度', [
        ('[1., 1., 0., 1.]', '[1., 1., 1., 1.]', '这是故意标错的对照。环境位置被误当作模型动作。'),
        ('logp.grad[2] == 0 and logp.grad[3] != 0', 'torch.allclose(logp.grad, torch.full_like(logp, -0.25))', '四个位置平分梯度，错误标记的环境位置也收到更新信号。')]),
    22: ('增加一个很短的验证批次', [
        ('(8, 2.)]', '(8, 2.), (2, 0.)]', '新批次有两个有效词，平均负对数似然为 0。'),
        ('nll - 1.8', 'nll - 1.5', '总损失仍为 18，分母从 10 增至 12。')]),
    23: ('把存储精度换成 bfloat16', [
        ('w.half()', 'w.bfloat16()', '只改变权重往返使用的数据类型，其余计算仍为 float32。'),
        ('仅权重经过 fp16', '仅权重经过 bf16', '输出提示同步改为实际使用的数据类型。')]),
    24: ('把学习率调成零', [
        ('lr=0.001', 'lr=0.0', '仍跑前向和反向，但是本轮优化器的更新量乘以零。'),
        ('assert delta > 0', 'assert delta == 0', '检查权重完全保留了更新前的值。')]),
}


def load_labs():
    labs = {1: ('两条序列上的完整训练与贪心生成', (EXPERIMENTS / 'lab_01.py').read_text())}
    for section in (SOURCE / 'labs.txt').read_text().split('##')[1:]:
        heading, code = section.split('\n', 1)
        number, name = heading.split(' ', 1)
        labs[int(number)] = name, code
    return labs


def variant(number, code):
    title, edits = CHANGES[number]
    lines = code.splitlines()
    changes = []
    for old, new, reason in edits:
        matches = [i for i, line in enumerate(lines) if old in line]
        if len(matches) != 1:
            raise ValueError(f'第 {number} 章没有唯一的改动位置 {old!r}')
        index, = matches
        original = lines[index]
        lines[index] = original.replace(old, new)
        changes.append((index + 1, original, lines[index], reason))
    return title, '\n'.join(lines) + '\n', changes


def record_runs():
    """Run both scripts and capture each print with its line in the exercise."""
    import builtins
    import contextlib
    import io
    import os
    import sys
    os.chdir(EXPERIMENTS)
    sys.path.insert(0, str(EXPERIMENTS))
    records = {}
    for number, (_, code) in load_labs().items():
        records[number] = {}
        for name, script in [('original', code), ('changed', variant(number, code)[1])]:
            output = io.StringIO()
            rows = []

            def traced_print(*args, **kwargs):
                line = sys._getframe(1).f_lineno
                offset = output.tell()
                builtins.print(*args, **kwargs)
                for text in output.getvalue()[offset:].splitlines():
                    rows.append({'line': line, 'text': text})

            with contextlib.redirect_stdout(output):
                exec(compile(script, f'lab_{number:02}.py', 'exec'),
                     {'__name__': '__main__', 'print': traced_print})
            assert rows and '\n'.join(row['text'] for row in rows) == output.getvalue().rstrip('\n')
            records[number][name] = rows
            print(f'{number:02} {name} OK', flush=True)
    (SOURCE / 'runs.json').write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    record_runs()
