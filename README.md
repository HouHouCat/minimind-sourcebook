# MiniMind 从原理到源码

如果只看到「我喜欢吃」，你会怎么接下去？这本中文 MiniMind-3 学习手册从这道填空题开始。前三章依次讲模型在猜什么、文字怎样变成编号、哪些答案需要评分。后面再打开注意力、KV Cache、训练和 Agentic RL 的实现。

24 章都按小步展开。读理论时先手算一次，再做两道随读题。切到代码页，可以用相同的例子对照源码行号，最后跑实验核对输出。

- [HTML 教材](index.html) · 下载后用浏览器打开，支持离线阅读。
- [24 个 Python 实验与上游源码](minimind-labs.zip) · 解压后按包内说明逐章运行。
- [可编辑教材内容与构建脚本](source/) · 可自行修改章节后重新生成网页。

## 跑第一个实验

解压实验包，在终端进入包含 `lab_01.py` 的目录。以下是教材实测环境，使用 Python 3.13 和 macOS CPU。

```bash
cd minimind-labs
python3 -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.13.0 transformers==4.57.6
python lab_01.py
python lab_06.py
python lab_10.py
```

第 01 章的教学脚本先用两条短序列展示模型如何猜下一项，代码页再对照官方 MiniMind 的标签移位。第 06 章验证 GQA 的头映射，第 10 章用官方模型代码比较完整前向和逐 token 解码的结果。第 02、10、24 章使用压缩包内的官方词表或模型类。各章练习无需下载预训练权重。

## 重建网页

在仓库根目录运行以下命令。章节与实验说明保存在 `source/`。

```bash
python -m pip install pygments
python source/build_book.py
```

## 版本与许可

教材按 MiniMind 上游提交 [`96de892`](https://github.com/jingyaogong/minimind/tree/96de8920ad12d888fb5c1c8ab4a42065f4c2ed98) 注释源码。感谢 [MiniMind](https://github.com/jingyaogong/minimind) 作者及贡献者。上游代码保留 Apache-2.0 许可，教材及配套练习亦采用 [Apache-2.0](LICENSE)。
