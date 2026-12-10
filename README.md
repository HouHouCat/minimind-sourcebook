# MiniMind 从原理到源码

如果只看到「我喜欢吃」，你会怎么接下去？这本中文 MiniMind-3 学习手册从这道填空题开始。前三章依次讲模型在猜什么、文字怎样变成编号、哪些答案需要评分。后面再打开注意力、KV Cache、训练和 Agentic RL 的实现。

每章都可以从图、代码或运行结果开始。比如第 05 章，把三个数中的最后一个从 8 拖到 14。注意力图会显示前两个位置仍读出 2 和 3.5，最后一个位置变为 7。点图下面的链接，就能找到遮住未来位置的那行 Python。

代码精读把每一行原文和中文注解放在一起。实验页收录了原版与改动版在 CPU 上的终端输出。点输出旁的行号，就会跳到打印它的语句。你也可以下载两份脚本，按页上的命令自己重跑。

- [HTML 教材](index.html) · 下载后用浏览器打开，支持离线阅读。
- [24 组 Python 实验（原版及改动版）与上游源码](minimind-labs.zip) · 解压后按包内说明逐章运行。
- [可编辑教材内容与构建脚本](source/) · 可自行修改章节后重新生成网页。

## 跑第一个实验

解压实验包，在终端进入包含 `lab_01.py` 的目录。以下是教材实测环境，使用 Python 3.13 和 macOS CPU。

```bash
cd minimind-labs
python3 -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.13.0 transformers==4.57.6
python lab_01.py
python lab_01_changed.py
```

第 01 章用两条短序列训练一个小模型。原版把提示 `[1, 2, 3]` 续写成 `[1, 2, 3, 4, 5, 6]`。改动版只生成一步，输出 `[1, 2, 3, 4]`。代码页还给出了官方 MiniMind 的标签移位实现。第 06 章验证 GQA 的头映射，第 10 章用官方模型代码比较完整前向和逐 token 解码的结果。第 02、10、24 章使用压缩包内的官方词表或模型类。各章练习无需下载预训练权重。

## 重建网页

在仓库根目录运行以下命令。章节与实验说明保存在 `source/`。

```bash
python -m pip install pygments
python source/build_book.py
```

想重新采集 48 份实验输出时，在装有上述 PyTorch 和 Transformers 的环境执行 `python source/lesson_labs.py`，再重建网页。每行输出及其打印位置保存在 `source/runs.json`。

## 版本与许可

教材按 MiniMind 上游提交 [`96de892`](https://github.com/jingyaogong/minimind/tree/96de8920ad12d888fb5c1c8ab4a42065f4c2ed98) 注释源码。感谢 [MiniMind](https://github.com/jingyaogong/minimind) 作者及贡献者。上游代码保留 Apache-2.0 许可，教材及配套练习亦采用 [Apache-2.0](LICENSE)。
