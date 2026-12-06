"""一个用于学习的极简 Decoder-only Transformer。不是 MiniMind 官方源码。
运行：python minimind_tiny_from_scratch.py
"""
import torch
from torch import nn
import torch.nn.functional as F


class RMSNorm(nn.Module):
    def __init__(self, hidden_size, eps=1e-6):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(hidden_size))

    def forward(self, x):
        # 最后一个维度 C：每个 Token 独立做归一化
        scale = torch.rsqrt(x.pow(2).mean(dim=-1, keepdim=True) + self.eps)
        return x * scale * self.weight


class CausalSelfAttention(nn.Module):
    def __init__(self, hidden_size, num_heads):
        super().__init__()
        assert hidden_size % num_heads == 0
        self.num_heads = num_heads
        self.head_dim = hidden_size // num_heads
        self.q_proj = nn.Linear(hidden_size, hidden_size, bias=False)
        self.k_proj = nn.Linear(hidden_size, hidden_size, bias=False)
        self.v_proj = nn.Linear(hidden_size, hidden_size, bias=False)
        self.o_proj = nn.Linear(hidden_size, hidden_size, bias=False)

    def forward(self, x):
        B, T, C = x.shape
        H, D = self.num_heads, self.head_dim
        q = self.q_proj(x).reshape(B, T, H, D).transpose(1, 2)
        k = self.k_proj(x).reshape(B, T, H, D).transpose(1, 2)
        v = self.v_proj(x).reshape(B, T, H, D).transpose(1, 2)

        scores = (q @ k.transpose(-2, -1)) / (D ** 0.5)
        future = torch.triu(torch.ones(T, T, device=x.device, dtype=torch.bool), diagonal=1)
        scores = scores.masked_fill(future, float('-inf'))
        weights = F.softmax(scores, dim=-1)
        out = weights @ v  # [B,H,T,D]
        out = out.transpose(1, 2).contiguous().reshape(B, T, C)
        return self.o_proj(out)


class SwiGLU(nn.Module):
    def __init__(self, hidden_size, intermediate_size):
        super().__init__()
        self.gate = nn.Linear(hidden_size, intermediate_size, bias=False)
        self.up = nn.Linear(hidden_size, intermediate_size, bias=False)
        self.down = nn.Linear(intermediate_size, hidden_size, bias=False)

    def forward(self, x):
        return self.down(F.silu(self.gate(x)) * self.up(x))


class TransformerBlock(nn.Module):
    def __init__(self, hidden_size, num_heads, intermediate_size):
        super().__init__()
        self.attn_norm = RMSNorm(hidden_size)
        self.attn = CausalSelfAttention(hidden_size, num_heads)
        self.mlp_norm = RMSNorm(hidden_size)
        self.mlp = SwiGLU(hidden_size, intermediate_size)

    def forward(self, x):
        x = x + self.attn(self.attn_norm(x))
        x = x + self.mlp(self.mlp_norm(x))
        return x


class TinyDecoderLM(nn.Module):
    def __init__(self, vocab_size=16, hidden_size=32, num_heads=4, num_layers=2):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, hidden_size)
        self.blocks = nn.ModuleList([
            TransformerBlock(hidden_size, num_heads, intermediate_size=64)
            for _ in range(num_layers)
        ])
        self.final_norm = RMSNorm(hidden_size)
        self.lm_head = nn.Linear(hidden_size, vocab_size, bias=False)

    def forward(self, input_ids):
        x = self.embedding(input_ids)              # [B,T] -> [B,T,C]
        for block in self.blocks:
            x = block(x)                           # [B,T,C] -> [B,T,C]
        return self.lm_head(self.final_norm(x))   # [B,T,V]


def greedy_generate(model, prompt, num_new_tokens=3):
    model.eval()
    seq = prompt.clone()
    with torch.no_grad():
        for _ in range(num_new_tokens):
            logits = model(seq.unsqueeze(0))       # 演示版：每次重算整个前缀，未用 KV Cache
            next_id = logits[0, -1].argmax().view(1)
            seq = torch.cat([seq, next_id], dim=0)
    return seq


def main():
    torch.manual_seed(0)
    vocab_size = 16
    model = TinyDecoderLM(vocab_size=vocab_size)
    input_ids = torch.tensor([
        [1, 2, 3, 4, 5, 6],
        [2, 3, 4, 5, 6, 7],
    ])
    logits = model(input_ids)
    print('input_ids.shape:', tuple(input_ids.shape))
    print('logits.shape:   ', tuple(logits.shape))

    optimizer = torch.optim.AdamW(model.parameters(), lr=0.01)
    model.train()
    for step in range(31):
        logits = model(input_ids)                 # [B,T,V]
        targets = input_ids[:, 1:]               # 下一个 Token 是标签
        pred = logits[:, :-1, :]                 # 最后位置没有对应标签
        loss = F.cross_entropy(pred.reshape(-1, vocab_size), targets.reshape(-1))
        optimizer.zero_grad()
        loss.backward()
        if step == 0:
            print('q_proj has gradient:', model.blocks[0].attn.q_proj.weight.grad is not None)
            print('loss at step 0:     ', round(loss.item(), 4))
        optimizer.step()
        if step == 30:
            print('loss at step 30:    ', round(loss.item(), 4))

    prompt = torch.tensor([1, 2, 3])
    print('greedy generation:   ', greedy_generate(model, prompt).tolist())
    print('提示：只是两条样本上的记忆演示；不含真实 tokenizer / RoPE / GQA / KV Cache。')


if __name__ == '__main__':
    main()
