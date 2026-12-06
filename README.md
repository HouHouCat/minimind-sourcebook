# MiniMind 从原理到源码

一本中文 MiniMind-3 学习手册。24 章从两条短序列的最小训练开始，沿着 token 追到分词、GQA、RoPE、KV Cache、MoE、SFT、LoRA、蒸馏和强化学习，最后用工具调用、评估与部署把流程串起来。每章可以在理论推演和逐块代码之间切换，并附有可运行练习、CPU 实测输出和自测题。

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

第 01 章跑通一个两层 Decoder 的前向、反传和生成。第 06 章验证 GQA 的头映射。第 10 章调用官方模型类，比较完整前向和逐 token KV Cache 解码的 logits。第 02、10、24 章还使用压缩包内的官方词表或模型类。各章练习无需下载预训练权重。

## 重建网页

在仓库根目录运行以下命令。章节与实验说明保存在 `source/`。

```bash
python -m pip install pygments
python source/build_book.py
```

## 版本与许可

教材按 MiniMind 上游提交 [`96de892`](https://github.com/jingyaogong/minimind/tree/96de8920ad12d888fb5c1c8ab4a42065f4c2ed98) 注释源码。感谢 [MiniMind](https://github.com/jingyaogong/minimind) 作者及贡献者。上游代码保留 Apache-2.0 许可，教材及配套练习亦采用 [Apache-2.0](LICENSE)。
