"""Shared config for the open-model vendor collectors (vendor_deepseek, vendor_qwen, vendor_mistral, ...).

Pipeline (all re-runnable):
  1. vendor_open_fetch.py   -- list each org's HF repos (HF API), download README.md of the relevant repos
                               plus listed GitHub READMEs into data/raw/vendor_<org>/pages/
  2. vendor_open_parse.py   -- extract markdown/HTML tables, write data/normalized/vendor_<org>.csv
  3. vendor_open_meta.py    -- data/meta/models_vendor_open.csv from HF API metadata
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"

# key -> dict(org display name, HF authors, repo-name include regex, GitHub raw READMEs)
ORGS = {
    "deepseek": dict(arxiv=['2401.02954', '2401.06066', '2405.04434', '2406.11931', '2412.19437', '2501.12948', '2402.03300'], org="DeepSeek", authors=["deepseek-ai"], include=r".", alias=r"^(V\d(\.\d)?(-[A-Za-z]+)?|R1(-\w+)?)\b", github=[
        "deepseek-ai/DeepSeek-LLM", "deepseek-ai/DeepSeek-MoE", "deepseek-ai/DeepSeek-Coder",
        "deepseek-ai/DeepSeek-Math", "deepseek-ai/DeepSeek-V2", "deepseek-ai/DeepSeek-Coder-V2",
        "deepseek-ai/DeepSeek-V3", "deepseek-ai/DeepSeek-R1", "deepseek-ai/DeepSeek-Prover-V2",
        "deepseek-ai/DeepSeek-V3.2-Exp"]),
    "qwen": dict(blogs=[dict(name=x, raw=f"https://raw.githubusercontent.com/QwenLM/qwenlm.github.io/main/content/blog/{x}/index.md",
                           url=f"https://qwenlm.github.io/blog/{x}/") for x in ['codeqwen1.5', 'qvq-72b-preview', 'qvq-max-preview', 'qwen-agent-2405', 'qwen-max-0428', 'qwen-moe', 'qwen-mt', 'qwen-vl', 'qwen', 'qwen1.5-110b', 'qwen1.5-32b', 'qwen1.5', 'qwen2-audio', 'qwen2-math', 'qwen2-vl', 'qwen2.5-1m', 'qwen2.5-coder-family', 'qwen2.5-coder', 'qwen2.5-llm', 'qwen2.5-math', 'qwen2.5-max', 'qwen2.5-omni', 'qwen2.5-turbo', 'qwen2.5-vl-32b', 'qwen2.5-vl', 'qwen2.5', 'qwen2', 'qwen3-coder', 'qwen3', 'qwq-32b-preview', 'qwq-32b', 'qwq-max-preview']],
                 exclude=r'-vl-|vl-|qvq|omni|audio|image|-tts|asr|captioner|-math-rm|-prm|guard|embedding|reranker|mt-', arxiv=['2309.16609', '2407.10671', '2412.15115', '2505.09388', '2409.12186', '2409.12122'], org="Alibaba", authors=["Qwen"], include=r".", github=[
        "QwenLM/Qwen", "QwenLM/Qwen1.5", "QwenLM/Qwen2", "QwenLM/Qwen2.5", "QwenLM/Qwen3", "QwenLM/QwQ",
        "QwenLM/Qwen2.5-Coder", "QwenLM/Qwen2.5-Math", "QwenLM/Qwen3-Coder", "QwenLM/Qwen-Agent"]),
    "mistral": dict(alias=r"^(small|medium|large|tiny|nemo)\b", arxiv=['2310.06825', '2401.04088', '2506.10910'], org="Mistral AI", authors=["mistralai"], include=r".", github=[]),
    "moonshot": dict(arxiv=['2501.12599', '2507.20534'], org="Moonshot AI", authors=["moonshotai"], include=r".", alias=r"^K\d(\.\d)?\b", github=[
        "MoonshotAI/Kimi-K2", "MoonshotAI/Kimi-k1.5", "MoonshotAI/Kimi-Linear", "MoonshotAI/Moonlight",
        "MoonshotAI/Kimi-VL", "MoonshotAI/Kimi-Dev"]),
    "zhipu": dict(exclude=r'cogview|cogvideo|glm-4v|glm-?\d(\.\d)?v|visualglm|-vision|ocr|asr|tts|voice|image|edge-v', arxiv=['2406.12793', '2508.06471'], org="Zhipu AI", authors=["zai-org", "THUDM"], include=r"glm", github=[
        "THUDM/GLM-4", "THUDM/ChatGLM3", "THUDM/ChatGLM2-6B", "zai-org/GLM-4.5"]),
    "minimax": dict(arxiv=['2501.08313', '2506.13585'], org="MiniMax", authors=["MiniMaxAI"], include=r".", github=[
        "MiniMax-AI/MiniMax-01", "MiniMax-AI/MiniMax-M1", "MiniMax-AI/MiniMax-M2"]),
    "microsoft": dict(exclude=r'mediphi|pytdml|ground|paza', arxiv=['2309.05463', '2404.14219', '2412.08905', '2503.01743', '2504.21318'], org="Microsoft", authors=["microsoft"], include=r"phi", github=[]),
    "nvidia": dict(exclude=r'labs|parse|ocr|diariz|transcrib|voice|feedback|-edit|-select|hindi|image|diffusion|re-use|media|sigma|dflash|qa-4k|steerlm', arxiv=['2406.11704', '2504.03624', '2508.14444'], org="NVIDIA", authors=["nvidia"], include=r"nemotron|minitron", github=[]),
    "ai2": dict(exclude=r'molmoweb|olmocr|molmoact|molmopoint|ppo|open-instruct|gpt-neox|unsharded|steps|bolmo|scitulu|digits|twin', arxiv=['2402.00838', '2501.00656', '2411.15124'], org="AI2", authors=["allenai"], include=r"olmo|tulu|molmo", github=["allenai/OLMo"]),
    "cohere": dict(arxiv=['2504.00698'], org="Cohere", authors=["CohereLabs", "CohereForAI"], include=r"command|aya", github=[]),
    "yi": dict(exclude=r'-vl', arxiv=['2403.04652'], org="01.AI", authors=["01-ai"], include=r".", github=["01-ai/Yi", "01-ai/Yi-1.5"]),
    "amazon": dict(arxiv=['2506.12103'], org="Amazon", authors=["amazon"], include=r"nova|chronos-never", github=[]),
    "falcon": dict(exclude=r'tiny|ocr|perception|pre-|rw-|dev|vlm', arxiv=['2311.16867', '2507.22448'], org="TII", authors=["tiiuae"], include=r"falcon", github=[]),
    "baichuan": dict(exclude=r'omni|audio|-vl', arxiv=['2309.10305'], org="Baichuan", authors=["baichuan-inc"], include=r".", github=[
        "baichuan-inc/Baichuan-7B", "baichuan-inc/Baichuan-13B", "baichuan-inc/Baichuan2"]),
    "internlm": dict(exclude=r'xcomposer|reward|math-plus|internvl|-vl|plus-|-20b-', arxiv=['2403.17297'], org="Shanghai AI Lab", authors=["internlm"], include=r"internlm|intern-s1", github=[
        "InternLM/InternLM"]),
    "stepfun": dict(exclude=r'audio|video|edit|image|asr|tts|vl|gotocr|step1x', org="StepFun", authors=["stepfun-ai"], include=r"step", github=[]),
    "bytedance": dict(exclude=r'tars|bagel|video|image|audio|tts|asr|ocr|vl|seedream|depth|edit|3d|mano|dolphin|vae|seededit|seaweed', arxiv=['2504.13914'], org="ByteDance", authors=["ByteDance-Seed"], include=r".", github=[]),
}

EXCLUDE = re.compile(r"gguf|awq|gptq|int4|int8|\bfp8\b|-fp8|_fp8|fp4|nvfp4|mxfp4|mlx|bnb|4bit|8bit|onnx|quantized|"
                     r"w4a16|w8a8|exl2|eagle|-reward|reward-|\brm\b|-rm-|-rm$|prm|embed|rerank|-tts|tts-|asr|"
                     r"-hf$|-dpo-|draft|-mtp|ckpt|checkpoint|stage\d|-sft-|safety|guard|jailbreak|classifier|"
                     r"tokenizer|-lora|lora-|-adapter|-pt$|mmlu-|-init$|-intermediate|-early-|-step\d", re.I)


def safe_name(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s)
