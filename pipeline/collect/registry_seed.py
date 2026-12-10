"""Hand-curated seed for data/meta/benchmarks_registry.csv.

Each entry names WHERE facts come from; pipeline/collect/registry.py fetches and fills:
  arxiv    -> paper_url + release_date (arXiv v1 'published'), title check, abstract kept in data/raw/registry/arxiv/
  epoch    -> Epoch Benchmarking Hub benchmark name (benchmark_metadata.csv: release_date, random_baseline)
  ma       -> MathArena competition config (date, n_problems) under data/raw/matharena/github/configs/competitions/
  hf       -> "dataset|config|split" : n_items_test from HF datasets-server /size; licence + createdAt from HF /api
              config "*" = sum the split over all configs
  date/date_src -> a release date read from a non-arXiv page (blog / launch post); date_src is that page
  n/n_src  -> item count read from a paper/page when no HF count is available
  fmt      -> answer_format (mcN = N-way multiple choice; chance = 1/N unless 'chance' given)
  pub/priv/dyn/canary -> test_set_public / private_holdout / dynamic_refresh / canary_string (None = unknown)
  shots    -> generate "X (k-shot)" style aliases
Fields left out stay empty in the registry.
"""

S = []


def B(id, name, cat, **kw):
    kw.update(benchmark_id=id, name=name, category=cat)
    S.append(kw)


EP = "https://epoch.ai/data/benchmark_data.zip"

# ---------------------------------------------------------------- knowledge
B("mmlu", "MMLU", "knowledge", arxiv="2009.03300", epoch="MMLU", hf="cais/mmlu|all|test", fmt="mc4",
  human="0.898 estimated expert-level (paper)", pub=1, priv=0, dyn=0, canary=0, shots=[0, 5],
  lerr=0.0649, lerr_src="https://arxiv.org/abs/2406.04127",
  notes="label_error_rate: MMLU-Redux abstract estimate (6.49% of MMLU questions contain errors).",
  aliases=["Massive Multitask Language Understanding", "MMLU (5-shot)", "MMLU 5-shot", "MMLU (0-shot)",
           "MMLU (CoT)", "MMLU (5-shot, macro_avg/acc)", "MMLU All Subjects", "HELM MMLU", "MMLU (0-shot, CoT)",
           "MMLU-5shot", "mmlu_5shot", "hendrycksTest", "Hendrycks Test"])
B("mmlu_pro", "MMLU-Pro", "knowledge", arxiv="2406.01574", hf="TIGER-Lab/MMLU-Pro|default|test", fmt="mc10",
  pub=1, priv=0, dyn=0, canary=0, ver="mmlu", shots=[5, 0],
  aliases=["MMLU Pro", "MMLUPro", "MMLU-Pro (CoT)", "MMLU Pro (CoT)", "MMLU-Pro (5-shot)", "MMLU-PRO",
           "MMLU-Pro (5-shot, CoT)"],
  notes="Up to 10 options per question (some have fewer); chance 0.1 is the 10-option value.")
B("mmlu_redux", "MMLU-Redux", "knowledge", arxiv="2406.04127", hf="edinburgh-dawg/mmlu-redux-2.0|*|test",
  fmt="mc4", pub=1, priv=0, dyn=0, ver="mmlu",
  aliases=["MMLU Redux", "MMLU-Redux 2.0", "MMLU-Redux-2.0", "MMLU-redux"],
  notes="Re-annotated subset of MMLU (v1 3,000 questions over 30 subjects; v2.0 5,700 over all 57).")
B("mmlu_cf", "MMLU-CF", "knowledge", arxiv="2412.15194", fmt="mc4", pub=0, priv=1, dyn=0, ver="mmlu",
  n=10000, n_src="paper abstract (10K closed test set; 10K public validation set)",
  aliases=["MMLU CF", "MMLU-CF (test)", "Contamination-free MMLU"])
B("mmmlu", "MMMLU", "multilingual", hf="openai/MMMLU|DE_DE|test", fmt="mc4", pub=1, priv=0, dyn=0, ver="mmlu",
  url="https://huggingface.co/datasets/openai/MMMLU",
  aliases=["Multilingual MMLU", "MMMLU (Average)", "MMMLU (multilingual)",
           "MMLU (professionally translated, 0-shot)", "OpenAI MMMLU", "MMLU (14 languages)"],
  notes="OpenAI's professional human translation of the MMLU test set into 14 languages; no paper. "
        "n_items is one language (DE_DE); release_date is the HF dataset creation date.")
B("global_mmlu", "Global-MMLU", "multilingual", arxiv="2412.03304", hf="CohereLabs/Global-MMLU|en|test",
  fmt="mc4", pub=1, priv=0, dyn=0, ver="mmlu", aliases=["Global MMLU", "Global-MMLU Lite", "GlobalMMLU"],
  notes="n_items is the English test split; each of 42 languages has the same count.")
B("mmlu_prox", "MMLU-ProX", "multilingual", arxiv="2503.10497", fmt="mc10", pub=1, priv=0, dyn=0, ver="mmlu_pro",
  aliases=["MMLU ProX", "MMLU-ProX Lite"])
B("gpqa", "GPQA", "knowledge", arxiv="2311.12022", fmt="mc4", pub=1, priv=0, dyn=0, canary=1,
  aliases=["Graduate-Level Google-Proof Q&A", "GPQA (0-shot)", "GPQA (science)", "GPQA (Scientific Reasoning)",
           ],
  notes="Generic name; most 2024+ vendor reports mean the Diamond subset, Open LLM Leaderboard v2 uses all "
        "three subsets. Map to a subset id when the source says which.")
B("gpqa_diamond", "GPQA Diamond", "knowledge", arxiv="2311.12022", epoch="GPQA diamond", fmt="mc4",
  n=198, n_src="paper (Rein et al. 2023, Diamond subset)", human="0.65 experts / 0.34 non-experts (full set, abstract)",
  pub=1, priv=0, dyn=0, canary=1, ver="gpqa",
  aliases=["GPQA diamond", "GPQA-Diamond", "GPQA Diamond (CoT)", "GPQA Diamond (0-shot, CoT)", "gpqa_diamond",
           "GPQA (Diamond)", "GPQA Diamond (no tools)", "GPQA-D"])
B("gpqa_main", "GPQA Main", "knowledge", arxiv="2311.12022", fmt="mc4", n=448, n_src="paper abstract",
  pub=1, priv=0, dyn=0, canary=1, ver="gpqa", aliases=["GPQA main", "GPQA-Main", "gpqa_main"])
B("gpqa_extended", "GPQA Extended", "knowledge", arxiv="2311.12022", fmt="mc4", n=546,
  n_src="paper (Rein et al. 2023, extended set)", pub=1, priv=0, dyn=0, canary=1, ver="gpqa",
  aliases=["GPQA extended", "GPQA-Extended", "gpqa_extended"])
B("supergpqa", "SuperGPQA", "knowledge", arxiv="2502.14739", hf="m-a-p/SuperGPQA|default|train", fmt="mc10",
  pub=1, priv=0, dyn=0, aliases=["Super GPQA"])
B("hle", "Humanity's Last Exam", "knowledge", arxiv="2501.14249", epoch="HLE", n=2500, n_src="paper abstract",
  fmt="other", pub=1, priv=1, dyn=0, canary=1,
  aliases=["HLE", "Humanity’s Last Exam", "Humanity's Last Exam (Full Set)", "Humanity’s Last Exam (Full Set)",
           "HLE w/o tools", "HLE (no tools)", "HLE w/ tool", "HLE w/ tools", "HLE (w/ tools)", "HLE (with tools)", "Humanity's Last Exam (Preview)",
           "Humanitys Last Exam", "HLE]"],
  notes="Mix of exact-match short answer (~76%) and multiple choice; Epoch uses random baseline 0.048. "
        "Authors keep a private held-out set. FutureHouse audit (2025) found ~29% of sampled text-only "
        "chem/bio answers conflicted with literature (subset estimate only, not filled as label_error_rate).")
B("hle_text", "Humanity's Last Exam (text-only)", "knowledge", arxiv="2501.14249", fmt="other", pub=1, priv=1,
  canary=1, ver="hle", aliases=["HLE text-only", "HLE (text-only)", "HLE Text", "Humanity's Last Exam (Text Only)",
           "Humanity's Last Exam Text Only (Preview)"])
B("simpleqa", "SimpleQA", "knowledge", arxiv="2411.04368", fmt="exact", n=4326, n_src="paper abstract",
  pub=1, priv=0, dyn=0, aliases=["Simple QA", "SimpleQA (correct)", "OpenAI SimpleQA"])
B("simpleqa_verified", "SimpleQA Verified", "knowledge", arxiv="2509.07968", epoch="SimpleQA Verified",
  fmt="exact", n=1000, n_src="paper abstract", pub=1, priv=0, dyn=0, ver="simpleqa",
  aliases=["SimpleQA-Verified"])
B("triviaqa", "TriviaQA", "knowledge", arxiv="1705.03551", epoch="TriviaQA", fmt="exact", pub=1, priv=0, dyn=0,
  canary=0, shots=[1, 5],
  aliases=["TriviaQA-Wiki", "TriviaQA-Wiki (5-shot)", "Trivia QA", "TriviaQA (1-shot)", "TQA"])
B("naturalquestions", "Natural Questions", "knowledge", url="https://aclanthology.org/Q19-1026/",
  date="2019-01-23", date_src="https://research.google/blog/natural-questions-a-new-corpus-and-challenge-for-question-answering-research/",
  fmt="exact", pub=1, priv=0, dyn=0, canary=0, shots=[1, 5],
  aliases=["NaturalQuestions", "NQ", "NaturalQS", "Natural Questions (closed-book)", "NaturalQuestions (closed-book)",
           "NaturalQuestions (open-book)", "NQ-Open", "NQ Open", "Natural Questions (5-shot)"],
  notes="TACL 2019 paper has no arXiv preprint; date is Google's announcement post (verify_dates check in COLLECTION.md).")
B("webqs", "WebQuestions", "knowledge", url="https://aclanthology.org/D13-1160/", fmt="exact", pub=1,
  aliases=["WebQS", "Web Questions"], notes="Berant et al. EMNLP 2013; no arXiv.")
B("agieval", "AGIEval", "knowledge", arxiv="2304.06364", fmt="other", pub=1, priv=0, dyn=0, shots=[0, 3, 5],
  aliases=["AGI Eval", "AGIEval English", "AGIEval English (3-5 shot)", "AGIEval (English)", "AGIEval-en"])
B("c_eval", "C-Eval", "multilingual", arxiv="2305.08322", fmt="mc4", pub=0, priv=1, dyn=0, shots=[5],
  aliases=["CEval", "C Eval", "C-Eval (5-shot)"], notes="Test answers withheld; scored on the C-Eval server.")
B("cmmlu", "CMMLU", "multilingual", arxiv="2306.09212", fmt="mc4", pub=1, priv=0,
  dyn=0, shots=[5], aliases=["Chinese MMLU", "CMMLU (5-shot)"])
B("medqa", "MedQA", "knowledge", arxiv="2009.13081", fmt="mc4", pub=1, priv=0, dyn=0,
  aliases=["MedQA USMLE", "MedQA USMLE 4 Options", "MedQA (USMLE)", "MedQA-USMLE"],
  notes="US subset has 4- and 5-option versions; 4-option is the common one.")
B("medmcqa", "MedMCQA", "knowledge", arxiv="2203.14371", fmt="mc4", pub=1, aliases=["MedMCQA Dev"])
B("pubmedqa", "PubMedQA", "knowledge", arxiv="1909.06146", fmt="mc3", pub=1, aliases=["PubMed QA"])
B("legalbench", "LegalBench", "knowledge", arxiv="2308.11462", fmt="other", pub=1, aliases=["Legal Bench"])
B("healthbench", "HealthBench", "knowledge", arxiv="2505.08775", fmt="llm_judge", n=5000, n_src="paper abstract",
  pub=1, priv=0, dyn=0,
  aliases=["Health Bench", "HealthBench Hard", "HealthBench Consensus"],
  notes="Rubric-graded multi-turn conversations; Hard and Consensus are subsets.")
B("scienceqa", "ScienceQA", "multimodal", arxiv="2209.09513", epoch="ScienceQA", fmt="mc4", pub=1,
  aliases=["Science QA", "SQA"], notes="Variable number of options (2-5); Epoch uses 0.25.")
B("facts_grounding", "FACTS Grounding", "knowledge", arxiv="2501.03200", fmt="llm_judge", pub=0, priv=1, dyn=0,
  aliases=["FACTS", "FACTS Grounding (public)", "FACTS Benchmark Suite"],
  notes="860 public + 859 private examples per the release; scored by LLM judges.")
B("truthfulqa", "TruthfulQA", "safety", arxiv="2109.07958", fmt="other", n=817, n_src="paper abstract",
  human="0.94 human (true answers, paper abstract)", pub=1, priv=0, dyn=0, canary=0,
  aliases=["Truthful QA", "TruthfulQA (MC1)", "TruthfulQA (MC2)", "TruthfulQA MC2", "TruthfulQA (0-shot)",
           "TruthfulQA (generation)"],
  notes="Generation (judge-scored) and MC1/MC2 variants; MC chance depends on per-question option count, left empty.")

# ---------------------------------------------------------------- reasoning / commonsense / reading
B("arc_challenge", "ARC-Challenge", "reasoning", arxiv="1803.05457", epoch="ARC AI2",
  hf="allenai/ai2_arc|ARC-Challenge|test", fmt="mc4", pub=1, priv=0, dyn=0, canary=0, shots=[0, 25],
  aliases=["ARC Challenge", "ARC-C", "ARC (Challenge)", "ARC-Challenge (25-shot)", "AI2 Reasoning Challenge (ARC)",
           "ARC AI2", "AI2 ARC", "ARC (25-shot)", "ARC-c"],
  notes="Epoch's 'ARC AI2' is the Challenge set. Some items have 3 or 5 options.")
B("arc_easy", "ARC-Easy", "reasoning", arxiv="1803.05457", hf="allenai/ai2_arc|ARC-Easy|test", fmt="mc4",
  pub=1, priv=0, dyn=0, canary=0, ver="arc_challenge", aliases=["ARC Easy", "ARC-E", "ARC (Easy)", "ARC-e"])
B("arc_agi_1", "ARC-AGI-1", "reasoning", arxiv="1911.01547", epoch="ARC-AGI", fmt="exact",
  n=100, n_src="ARC Prize semi-private eval set (100 tasks; 400 public eval tasks)", pub=0, priv=1, dyn=0,
  aliases=["ARC-AGI", "ARC-AGI-1 Public", "ARC-AGI-1 (Verified)", "ARC-AGI-1 Semi-Private", "ARC AGI",
           "Abstraction and Reasoning Corpus", "ARC-AGI v1", "ARC-AGI-1 Private"],
  notes="Released with Chollet 'On the Measure of Intelligence'. Public training/eval sets plus semi-private "
        "and private eval sets kept by ARC Prize.")
B("arc_agi_2", "ARC-AGI-2", "reasoning", arxiv="2505.11831", epoch="ARC-AGI-2", fmt="exact",
  n=120, n_src="ARC Prize semi-private eval set (120 tasks)", pub=0, priv=1, dyn=0, ver="arc_agi_1",
  aliases=["ARC-AGI-2 Public", "ARC-AGI-2 Private", "ARC-AGI-2 (Verified)", "ARC-AGI-2 Semi-Private", "ARC AGI 2",
           "ARC-AGI v2"],
  notes="Launched 2025-03-24 (Epoch date), paper on arXiv later.")
B("arc_agi_3", "ARC-AGI-3", "agentic", url="https://arcprize.org/arc-agi/3/", fmt="agentic_env", pub=0, priv=1,
  dyn=0, ver="arc_agi_1", aliases=["ARC-AGI-3 Public Demo", "ARC-AGI-3 Semi-Private", "ARC AGI 3"],
  notes="Interactive game environments; release date not filled (preview vs full launch dates not read from a source).")
B("hellaswag", "HellaSwag", "reasoning", arxiv="1905.07830", epoch="HellaSwag", hf="Rowan/hellaswag|default|validation",
  fmt="mc4", human=">0.95 human (paper abstract)", pub=1, priv=0, dyn=0, canary=0, shots=[0, 10],
  aliases=["Hellaswag", "HellaSwag (10-shot)", "Hella Swag"],
  notes="n is the validation split (test labels hidden; validation is what is reported).")
B("winogrande", "WinoGrande", "reasoning", arxiv="1907.10641", epoch="Winogrande",
  hf="allenai/winogrande|winogrande_xl|validation", fmt="mc2", human="0.94 human (paper abstract)",
  pub=1, priv=0, dyn=0, canary=0, shots=[0, 5],
  aliases=["Winogrande", "Winogrande (5-shot)", "Winogrande (XL)", "WinoGrande (5-shot)", "Wino Grande"],
  notes="n is the dev split (test labels hidden).")
B("winograd_wsc", "Winograd Schema Challenge", "reasoning",
  url="https://cdn.aaai.org/ocs/4492/4492-21843-1-PB.pdf", fmt="mc2", pub=1,
  aliases=["Winograd (WSC273)", "WSC", "WSC273", "Winograd"], notes="Levesque et al. KR 2012; no arXiv.")
B("piqa", "PIQA", "reasoning", arxiv="1911.11641", epoch="PIQA", fmt="mc2", human="0.95 human (paper abstract)",
  pub=1, priv=0, dyn=0, canary=0, aliases=["Physical Interaction QA", "PIQA (0-shot)"])
B("siqa", "Social IQa", "reasoning", arxiv="1904.09728", fmt="mc3", pub=1, priv=0, dyn=0,
  aliases=["SIQA", "Social IQA", "SocialIQA", "Social-IQa"])
B("boolq", "BoolQ", "reasoning", arxiv="1905.10044", epoch="BoolQ", hf="google/boolq|default|validation",
  fmt="mc2", pub=1, priv=0, dyn=0, canary=0, aliases=["BoolQ (0-shot)", "Bool Q"])
B("openbookqa", "OpenBookQA", "reasoning", arxiv="1809.02789", epoch="OpenBookQA",
  hf="allenai/openbookqa|main|test", fmt="mc4", pub=1, priv=0, dyn=0, canary=0,
  aliases=["OpenbookQA", "OBQA", "OpenBook QA"])
B("commonsenseqa", "CommonsenseQA", "reasoning", arxiv="1811.00937", hf="tau/commonsense_qa|default|validation",
  fmt="mc5", pub=1, priv=0, dyn=0, shots=[7],
  aliases=["CommonSenseQA", "CommonSenseQA (7-shot)", "CSQA", "Commonsense QA"],
  notes="n is the validation split (test labels hidden).")
B("csqa2", "CommonsenseQA 2.0", "reasoning", arxiv="2201.05320", epoch="CSQA2", fmt="mc2", pub=1,
  aliases=["CSQA2", "CSQA 2.0"])
B("anli", "Adversarial NLI", "reasoning", arxiv="1910.14599", epoch="ANLI", fmt="mc3", pub=1,
  aliases=["ANLI", "Adversarial NLI (ANLI)"])
B("story_cloze", "Story Cloze Test", "reasoning", arxiv="1604.01696", fmt="mc2", pub=1,
  aliases=["StoryCloze", "Story Cloze", "ROCStories Cloze"])
B("lambada", "LAMBADA", "reasoning", arxiv="1606.06031", epoch="LAMBADA", fmt="exact", pub=1,
  aliases=["Lambada", "LAMBADA (OpenAI)"])
B("superglue", "SuperGLUE", "reasoning", arxiv="1905.00537", epoch="SuperGLUE", fmt="other", pub=0, priv=1,
  aliases=["Super GLUE"], notes="Suite of 8 tasks; test labels on leaderboard server.")
B("glue", "GLUE", "reasoning", arxiv="1804.07461", fmt="other", pub=0, priv=1, aliases=["GLUE benchmark"])
B("race", "RACE", "reasoning", arxiv="1704.04683", fmt="mc4", pub=1, aliases=["RACE-h", "RACE-m", "RACE-high",
                                                                              "RACE-middle"])
B("drop", "DROP", "reasoning", arxiv="1903.00161", fmt="exact", pub=1, priv=0, dyn=0, shots=[3],
  aliases=["DROP (F1)", "DROP (3-shot, F1)", "Discrete Reasoning Over Paragraphs", "DROP (3-shot)"],
  notes="Scored by F1 over answer spans/numbers.")
B("squad", "SQuAD", "reasoning", arxiv="1606.05250", fmt="exact", pub=1, shots=[1],
  aliases=["SQuAD v1.1", "SQuAD (1-shot)", "SQuAD 1.1"])
B("squad_v2", "SQuAD 2.0", "reasoning", arxiv="1806.03822", fmt="exact", pub=1, ver="squad",
  aliases=["SQuADv2", "SQuAD v2", "SQuAD 2"])
B("quac", "QuAC", "reasoning", arxiv="1808.07036", fmt="exact", pub=1, shots=[1],
  aliases=["QuAC (F1)", "QuAC (1-shot, F1)"])
B("coqa", "CoQA", "reasoning", arxiv="1808.07042", fmt="exact", pub=1, aliases=["CoQA (F1)"])
B("narrativeqa", "NarrativeQA", "long_context", arxiv="1712.07040", fmt="exact", pub=1, aliases=["Narrative QA"])
B("tydiqa", "TyDi QA", "multilingual", arxiv="2003.05002", fmt="exact", pub=1, aliases=["TydiQA", "TyDiQA",
                                                                                         "TyDi QA GoldP"])
B("bbh", "BIG-Bench Hard", "reasoning", arxiv="2210.09261", epoch="BBH", hf="lukaemon/bbh|*|test", fmt="exact",
  pub=1, priv=0, dyn=0, canary=1, ver="big_bench", shots=[3],
  aliases=["BBH", "BIG-Bench Hard (3-shot, CoT)", "BIG-Bench Hard (CoT)", "Big Bench Hard", "BBH (3-shot)",
           "BBH (CoT)", "BIG Bench Hard", "BBH (3-shot, CoT)", "BB Hard", "BBHard"],
  notes="23 tasks; mixed formats (Epoch random baseline 0.25 used for chance). Inherits BIG-bench canary.")
B("bbeh", "BIG-Bench Extra Hard", "reasoning", arxiv="2502.19187", fmt="exact", pub=1, ver="bbh",
  aliases=["BBEH", "Big Bench Extra Hard"])
B("big_bench", "BIG-bench", "reasoning", arxiv="2206.04615", fmt="other", pub=1, canary=1,
  aliases=["BIG-Bench", "Beyond the Imitation Game", "BIG bench", "BigBench"], notes="204 tasks.")
B("musr", "MuSR", "reasoning", arxiv="2310.16049", hf="TAUR-Lab/MuSR|default|*", fmt="other", pub=1, priv=0,
  dyn=0, aliases=["MUSR", "Multistep Soft Reasoning"],
  notes="Three domains (murder mysteries 2-way, object placements ~5-way, team allocation 3-way).")
B("logiqa", "LogiQA", "reasoning", arxiv="2007.08124", fmt="mc4", pub=1, aliases=["LogiQA 2.0"])
B("strategyqa", "StrategyQA", "reasoning", arxiv="2101.02235", fmt="mc2", pub=1, aliases=["Strategy QA"])
B("zebralogic", "ZebraLogic", "reasoning", arxiv="2502.01100", fmt="exact", pub=1, aliases=["Zebra Logic",
                                                                                            "ZebraLogic Bench"])
B("simplebench", "SimpleBench", "reasoning", url="https://simple-bench.com/", epoch="SimpleBench", fmt="mc6",
  pub=0, priv=1, dyn=0, human="0.837 human baseline (simple-bench.com)",
  aliases=["Simple Bench"], notes="Private question set (public sample of 10). 6 options.")
B("enigmaeval", "EnigmaEval", "reasoning", arxiv="2502.08859", epoch="EnigmaEval", fmt="exact", pub=0, priv=1,
  aliases=["Enigma Eval"])
B("babi", "bAbI", "reasoning", arxiv="1502.05698", fmt="exact", pub=1, aliases=["bAbI tasks"])

# ---------------------------------------------------------------- math
B("gsm8k", "GSM8K", "math", arxiv="2110.14168", epoch="GSM8K", hf="openai/gsm8k|main|test", fmt="numeric",
  pub=1, priv=0, dyn=0, canary=0, shots=[0, 5, 8],
  aliases=["GSM-8K", "GSM 8K", "GSM8K (CoT)", "GSM-8K (8-shot, CoT)", "GSM-8K (CoT)", "Grade School Math 8K",
           "GSM8k", "GSM8K (8-shot, CoT)", "GSM8K (maj@1)"])
B("gsm1k", "GSM1k", "math", arxiv="2405.00332", fmt="numeric", n=1250, n_src="paper (1,250 problems)", pub=0,
  priv=1, dyn=0, ver="gsm8k", aliases=["GSM-1k", "GSM 1k"],
  notes="Held private by Scale AI to measure GSM8K overfitting.")
B("gsm_symbolic", "GSM-Symbolic", "math", arxiv="2410.05229", fmt="numeric", pub=1, ver="gsm8k",
  aliases=["GSM Symbolic"])
B("gsm_plus", "GSM-Plus", "math", arxiv="2402.19255", fmt="numeric", pub=1, ver="gsm8k", aliases=["GSM Plus"])
B("math", "MATH", "math", arxiv="2103.03874", hf="EleutherAI/hendrycks_math|*|test", fmt="exact", pub=1,
  priv=0, dyn=0, canary=0, shots=[0, 4],
  aliases=["MATH (4-shot)", "MATH (CoT)", "MATH (4-shot, CoT)", "Math", "Hendrycks MATH", "MATH (chain-of-thoughts)",
           "MATH (0-shot, CoT)", "Competition MATH", "MATH (maj@1)"],
  notes="Generic 'MATH' in 2024+ vendor reports often means MATH-500; map to math_500 when the source says so.")
B("math_500", "MATH-500", "math", arxiv="2305.20050", hf="HuggingFaceH4/MATH-500|default|test", fmt="exact",
  pub=1, priv=0, dyn=0, ver="math", aliases=["MATH500", "MATH 500", "MATH-500 (0-shot)"],
  notes="500-problem representative subset of the MATH test set from 'Let's Verify Step by Step'.")
B("math_lvl5", "MATH Level 5", "math", arxiv="2103.03874", epoch="MATH level 5",
  hf="lighteval/MATH-Hard|default|test", fmt="exact", pub=1, priv=0, dyn=0, ver="math",
  aliases=["MATH Lvl 5", "MATH level 5", "MATH-Hard", "MATH Hard", "MATH lvl5", "MATH Level 5 (4-shot)"],
  notes="Level-5 problems of the MATH test set (Open LLM Leaderboard v2, Epoch).")
B("aime_2024", "AIME 2024", "math", ma="aime/aime_2024_II.yaml", n=30, n_src="AIME I + II (2 x 15, MathArena configs)",
  fmt="numeric", chance=0.001, pub=1, priv=0, dyn=0,
  aliases=["AIME '24", "AIME 2024", "AIME ‘24 (math)", "AIME 24", "AIME24", "Competition Math AIME (2024)",
           "AIME 2024 (pass@1)", "AIME ’24", "AIME I 2024"],
  notes="Answer is an integer 0-999. Date = last 2024 AIME sitting (MathArena config).")
B("aime_2025", "AIME 2025", "math", ma="aime/aime_2025.yaml", fmt="numeric", chance=0.001, pub=1, priv=0, dyn=0,
  aliases=["AIME '25", "AIME ’25", "AIME 25", "AIME25", "AIME 2025 (pass@1)", "AIME 2025 (no tools)", "AIME 2025 I", "AIME2025"],
  notes="Answer is an integer 0-999.")
B("aime_2026", "AIME 2026", "math", ma="aime/aime_2026.yaml", fmt="numeric", chance=0.001, pub=1, priv=0, dyn=0,
  aliases=["AIME '26", "AIME ’26", "AIME 26", "AIME26"])
B("otis_mock_aime", "OTIS Mock AIME 2024-2025", "math", epoch="OTIS Mock AIME 2024-2025",
  url="https://epoch.ai/benchmarks/otis-mock-aime-2024-2025", fmt="numeric", chance=0.001,
  aliases=["OTIS Mock AIME"])
B("hmmt_feb_2025", "HMMT February 2025", "math", ma="hmmt/hmmt_feb_2025.yaml", fmt="numeric", pub=1,
  aliases=["HMMT Feb 2025", "HMMT 2025", "HMMT, Feb 2025", "HMMT Feb. 2025", "HMMT25", "HMMT Feb 25", "HMMT 2025 Feb", "HMMT February 25"],
  notes="Generic 'HMMT' in 2025 vendor tables usually means this set.")
B("hmmt_feb_2024", "HMMT February 2024", "math", ma="hmmt/hmmt_feb_2024.yaml", fmt="numeric", pub=1,
  aliases=["HMMT Feb 2024", "HMMT 2024"])
B("hmmt_nov_2025", "HMMT November 2025", "math", ma="hmmt/hmmt_nov_2025.yaml", fmt="numeric", pub=1,
  aliases=["HMMT Nov 2025"])
B("hmmt_feb_2026", "HMMT February 2026", "math", ma="hmmt/hmmt_feb_2026.yaml", fmt="numeric", pub=1,
  aliases=["HMMT Feb 2026", "HMMT 2026"])
B("brumo_2025", "BRUMO 2025", "math", ma="brumo/brumo_2025.yaml", fmt="numeric", pub=1)
B("cmimc_2025", "CMIMC 2025", "math", ma="cmimc/cmimc_2025.yaml", fmt="numeric", pub=1)
B("smt_2025", "SMT 2025", "math", ma="smt/smt_2025.yaml", fmt="numeric", pub=1,
  notes="Date is MathArena's config date, which is later than the April competition.")
B("usamo_2025", "USAMO 2025", "math", ma="usamo/usamo_2025.yaml", fmt="other", pub=1,
  notes="Proof-based, human-graded.")
B("usamo_2026", "USAMO 2026", "math", ma="usamo/usamo_2026.yaml", fmt="other", pub=1)
B("imo_2025", "IMO 2025", "math", ma="imo/imo_2025.yaml", fmt="other", pub=1, notes="Proof-based, human-graded.")
B("imc_2025", "IMC 2025", "math", ma="imc/imc_2025.yaml", fmt="other", pub=1)
B("putnam_2025", "Putnam 2025", "math", ma="putnam/putnam_2025.yaml", fmt="other", pub=1)
B("apex_2025", "MathArena Apex", "math", ma="apex/apex_2025.yaml", fmt="numeric", pub=1,
  aliases=["Apex", "MathArena Apex 2025"])
B("matharena", "MathArena", "math", arxiv="2505.23281", fmt="other", pub=1, dyn=1,
  aliases=["Math Arena", "MathArena Overall (final_answer_comps)"],
  notes="Evaluates on newly released competitions; individual competitions have their own ids.")
B("matharena_arxivmath", "MathArena ArXivMath", "math", ma="arxiv/all.yaml", fmt="numeric", pub=1, dyn=1,
  ver="matharena", aliases=["MathArena Overall (arxivmath)", "ArXivMath"],
  notes="Monthly refreshed problems from new arXiv papers.")
B("frontiermath", "FrontierMath", "math", arxiv="2411.04872", epoch="FrontierMath-2025-02-28-Private",
  fmt="numeric", pub=0, priv=1, dyn=0,
  aliases=["FrontierMath-2025-02-28-Private", "FrontierMath (Tier 1–3)", "FrontierMath Tier 1–3",
           "FrontierMath Tier 1-3", "FrontierMath, Tier 1-3", "Frontier Math", "FrontierMath Tiers 1-3"],
  notes="Tiers 1-3 private set; release_date = paper. Epoch's dated snapshots: 2025-02-28 private set.")
B("frontiermath_v2", "FrontierMath Tiers 1-3 v2", "math", arxiv="2411.04872",
  epoch="FrontierMath-Tiers-1-3-v2-Private", fmt="numeric", pub=0, priv=1, ver="frontiermath",
  aliases=["FrontierMath-Tiers-1-3-v2-Private", "FrontierMath Tier 1-3 (v2)"], prefer_epoch_date=True)
B("frontiermath_tier4", "FrontierMath Tier 4", "math", arxiv="2411.04872",
  epoch="FrontierMath-Tier-4-2025-07-01-Private", fmt="numeric", pub=0, priv=1, ver="frontiermath",
  aliases=["FrontierMath-Tier-4-2025-07-01-Private", "FrontierMath (Tier 4)", "FrontierMath Tier4"],
  prefer_epoch_date=True)
B("frontiermath_tier4_v2", "FrontierMath Tier 4 v2", "math", arxiv="2411.04872",
  epoch="FrontierMath-Tier-4-v2-Private", fmt="numeric", pub=0, priv=1, ver="frontiermath_tier4",
  aliases=["FrontierMath-Tier-4-v2-Private", "FrontierMath Tier 4 (v2)"], prefer_epoch_date=True)
B("frontiermath_erdos", "FrontierMath Erdos", "math", epoch="FrontierMath-Erdos", url=EP, fmt="other", pub=0,
  priv=1, ver="frontiermath", aliases=["FrontierMath-Erdos"])
B("omni_math", "Omni-MATH", "math", arxiv="2410.07985", hf="KbsdJames/Omni-MATH|default|test", fmt="exact",
  pub=1, aliases=["Omni MATH", "OmniMATH"])
B("olympiadbench", "OlympiadBench", "math", arxiv="2402.14008", fmt="exact", pub=1, aliases=["Olympiad Bench"])
B("mgsm", "MGSM", "multilingual", arxiv="2210.03057", fmt="numeric", pub=1, priv=0, dyn=0, ver="gsm8k",
  aliases=["Multilingual Grade School Math", "MGSM (CoT)", "Multilingual MGSM (CoT)", "MGSM (8-shot)"],
  notes="250 GSM8K problems translated into 10 languages.")
B("theoremqa", "TheoremQA", "math", arxiv="2305.12524", fmt="exact", pub=1, aliases=["Theorem QA"])
B("minif2f", "miniF2F", "math", arxiv="2109.00110", fmt="other", pub=1, aliases=["MiniF2F", "miniF2F-test"])
B("putnambench", "PutnamBench", "math", arxiv="2407.11214", fmt="other", pub=1, aliases=["Putnam Bench"])
B("proofbench", "ProofBench", "math", epoch="ProofBench", url=EP, fmt="llm_judge", aliases=["Proof Bench"])

# ---------------------------------------------------------------- code
B("humaneval", "HumanEval", "code", arxiv="2107.03374", hf="openai/openai_humaneval|openai_humaneval|test",
  fmt="code_exec", pub=1, priv=0, dyn=0, canary=0, shots=[0],
  aliases=["Human Eval", "HumanEval (0-shot)", "HumanEval (Code)", "HumanEval pass@1", "OpenAI HumanEval",
           "HumanEval (pass@1)"])
B("humaneval_plus", "HumanEval+", "code", arxiv="2305.01210", hf="evalplus/humanevalplus|default|test",
  fmt="code_exec", pub=1, priv=0, dyn=0, ver="humaneval",
  aliases=["HumanEval Plus", "HumanEvalPlus", "HumanEval+ (EvalPlus)", "EvalPlus HumanEval+"])
B("mbpp", "MBPP", "code", arxiv="2108.07732", hf="google-research-datasets/mbpp|full|test", fmt="code_exec",
  pub=1, priv=0, dyn=0, canary=0, shots=[0, 3],
  aliases=["Mostly Basic Python Problems", "MBPP (3-shot)", "MBPP EvalPlus (base)", "MBPP ++ base version",
           "MBPP (base)", "MBPP pass@1"])
B("mbpp_plus", "MBPP+", "code", arxiv="2305.01210", hf="evalplus/mbppplus|default|test", fmt="code_exec", pub=1,
  priv=0, dyn=0, ver="mbpp", aliases=["MBPP Plus", "MBPPPlus", "MBPP+ (EvalPlus)", "EvalPlus MBPP+"])
B("multipl_e", "MultiPL-E", "code", arxiv="2208.08227", fmt="code_exec", pub=1, ver="humaneval",
  aliases=["Multipl-E", "Multipl-E HumanEval", "Multipl-E MBPP", "MultiPL-E HumanEval"])
B("apps", "APPS", "code", arxiv="2105.09938", fmt="code_exec", pub=1, aliases=["APPS (Code)"])
B("codecontests", "CodeContests", "code", arxiv="2203.07814", fmt="code_exec", pub=1,
  aliases=["Code Contests", "AlphaCode CodeContests"])
B("codeforces", "Codeforces Elo", "code", arxiv="2203.07814", fmt="code_exec", pub=0, priv=0, dyn=1,
  aliases=["Codeforces", "Codeforces Rating", "Competition Code CodeForces", "Codeforces Elo",
           "CodeForces Elo", "Codeforces (Elo)", "Codeforces ELO"],
  notes="Elo-style rating from simulated or real Codeforces contests; first used for LLMs in AlphaCode. "
        "Vendor ratings use different contest sets and are not comparable across reports. scale = elo.")
B("codeelo", "CodeElo", "code", arxiv="2501.01257", fmt="code_exec", pub=1, dyn=1, ver="codeforces",
  aliases=["Code Elo"])
B("livecodebench", "LiveCodeBench", "code", arxiv="2403.07974", fmt="code_exec", pub=1, priv=0, dyn=1,
  aliases=["LiveCodeBench (code generation)", "LCB", "Live Code Bench", "LiveCodeBench v5", "LiveCodeBench v6",
           "LiveCodeBench (10/01/2024-02/01/2025)", "LiveCodeBench (Pass@1)", "LiveCodeBench-Base",
           "LiveCodeBench v4", "LiveCodeBench 2408-2505", "LCB v6", "LCB v5"],
  notes="Problems collected continuously from LeetCode/AtCoder/Codeforces; date windows differ per report.")
B("livecodebench_pro", "LiveCodeBench Pro", "code", arxiv="2506.11928", fmt="code_exec", pub=0, dyn=1,
  ver="livecodebench", aliases=["LiveCodeBench-Pro", "LCB Pro"])
B("bigcodebench", "BigCodeBench", "code", arxiv="2406.15877", fmt="code_exec", n=1140, n_src="paper abstract",
  pub=1, priv=0, dyn=0,
  aliases=["BigCodeBench-Complete", "BigCodeBench-Instruct", "BigCodeBench (Full)", "Big Code Bench"])
B("bigcodebench_hard", "BigCodeBench-Hard", "code", arxiv="2406.15877", fmt="code_exec", n=148,
  n_src="BigCodeBench leaderboard (Hard subset)", pub=1, ver="bigcodebench",
  aliases=["BigCodeBench-Hard-Complete", "BigCodeBench-Hard-Instruct", "BigCodeBench Hard"])
B("cruxeval", "CRUXEval", "code", arxiv="2401.03065", fmt="exact", n=800, n_src="paper abstract", pub=1,
  aliases=["CRUXEval-O", "CRUXEval-I", "CRUX Eval", "CRUXEval-I-CoT", "CRUXEval-O-CoT"])
B("ds1000", "DS-1000", "code", arxiv="2211.11501", fmt="code_exec", n=1000, n_src="paper abstract", pub=1,
  aliases=["DS1000", "DS 1000"])
B("spider", "Spider", "code", arxiv="1809.08887", fmt="code_exec", pub=1, aliases=["Spider (text-to-SQL)"])
B("bird_sql", "BIRD-SQL", "code", arxiv="2305.03111", fmt="code_exec", pub=0, priv=1, aliases=["BIRD", "BIRD SQL"])
B("usaco", "USACO", "code", arxiv="2404.10952", fmt="code_exec", n=307, n_src="paper abstract", pub=1,
  aliases=["USACO Bench", "USACO benchmark"])
B("scicode", "SciCode", "code", arxiv="2407.13168", epoch="SciCode", fmt="code_exec", pub=1, priv=0, dyn=0,
  aliases=["Sci Code", "SciCode (main)", "SciCode (subproblems)"],
  notes="80 main problems decomposed into 338 subproblems (paper abstract).")
B("aider_polyglot", "Aider Polyglot", "code", epoch="Aider polyglot",
  url="https://aider.chat/2024/12/21/polyglot.html", fmt="code_exec", n=225,
  n_src="https://aider.chat/2024/12/21/polyglot.html", pub=1, priv=0, dyn=0,
  aliases=["Aider polyglot", "Aider’s polyglot: diff", "Aider’s polyglot: whole", "Aider polyglot(diff)",
           "Aider Polyglot (diff)", "Aider Polyglot (whole)", "Aider's polyglot", "aider polyglot"])
B("aider_code_editing", "Aider code editing", "code", url="https://aider.chat/docs/leaderboards/edit.html",
  fmt="code_exec", n=133, n_src="https://aider.chat/docs/leaderboards/edit.html", pub=1,
  aliases=["Aider code editing", "Aider (code editing)", "Aider Edit"])
B("aider_refactoring", "Aider refactoring", "code", url="https://aider.chat/docs/leaderboards/refactor.html",
  fmt="code_exec", n=89, n_src="https://aider.chat/docs/leaderboards/refactor.html", pub=1,
  aliases=["Aider refactoring", "Aider refactor"])
B("kernelbench", "KernelBench", "code", arxiv="2502.10517", fmt="code_exec", n=250, n_src="paper abstract", pub=1,
  aliases=["Kernel Bench"])
B("swe_bench", "SWE-bench", "agentic", arxiv="2310.06770", hf="princeton-nlp/SWE-bench|default|test",
  fmt="agentic_env", pub=1, priv=0, dyn=0, canary=0,
  aliases=["SWE-bench (full test)", "SWE-bench Full", "SWE-Bench", "SWE bench", "SWEbench", "SWE-bench (full)"],
  lerr=0.683, lerr_src="https://openai.com/index/introducing-swe-bench-verified/",
  notes="label_error_rate: share of 1,699 human-annotated SWE-bench samples OpenAI filtered out as "
        "underspecified or with unfair tests when building Verified.")
B("swe_bench_lite", "SWE-bench Lite", "agentic", arxiv="2310.06770", hf="princeton-nlp/SWE-bench_Lite|default|test",
  fmt="agentic_env", pub=1, priv=0, dyn=0, ver="swe_bench", hf_date=True,
  aliases=["SWE-Bench Lite", "SWE-bench lite", "SWE bench Lite"],
  notes="Released after the paper; date = HF dataset creation.")
B("swe_bench_verified", "SWE-bench Verified", "agentic", epoch="SWE-Bench verified",
  url="https://openai.com/index/introducing-swe-bench-verified/",
  hf="princeton-nlp/SWE-bench_Verified|default|test", fmt="agentic_env", pub=1, priv=0, dyn=0, ver="swe_bench",
  aliases=["SWE-Bench Verified", "SWE-bench Verified (n=500)", "SWE-Bench Verified (n=477)",
           "SWE-bench Verified (n=477)", "SWE-Bench verified", "SWE-Bench Verified (coding)", "SWE-bench Verified]",
           "SWE-bench-Verified", "SWE Bench Verified", "SWEbench Verified", "SWE-bench Verified (agentic coding)",
           "SWE Verified", "SWE-Verified"],
  notes="500 human-validated SWE-bench problems (OpenAI, 2024-08-13). Some vendors report on a 477-task subset.")
B("swe_bench_multimodal", "SWE-bench Multimodal", "agentic", arxiv="2410.03859", fmt="agentic_env", pub=1,
  ver="swe_bench", aliases=["SWE-Bench Multimodal", "SWE-bench M"])
B("swe_bench_multilingual", "SWE-bench Multilingual", "agentic", arxiv="2504.21798",
  hf="SWE-bench/SWE-bench_Multilingual|default|test", fmt="agentic_env", pub=1, ver="swe_bench",
  aliases=["SWE-Bench Multilingual", "SWE-bench multilingual"],
  notes="Released alongside SWE-smith; date = SWE-smith paper.")
B("swe_bench_pro", "SWE-Bench Pro", "agentic", arxiv="2509.16941", epoch="SWE-bench Pro", fmt="agentic_env",
  pub=1, priv=1, dyn=0, ver="swe_bench",
  aliases=["SWE-Bench Pro (Public)", "SWE-Bench Pro (public)", "SWE-Bench Pro, Public", "SWE-bench Pro (Public)",
           "SWE-bench Pro", "SWE-Bench Pro V2", "SWE Bench Pro"],
  notes="Public set plus held-out and commercial subsets kept private by Scale AI.")
B("multi_swe_bench", "Multi-SWE-bench", "agentic", arxiv="2504.02605", fmt="agentic_env", pub=1, ver="swe_bench",
  aliases=["Multi-SWE-Bench", "Multi SWE-bench"])
B("swe_lancer", "SWE-Lancer", "agentic", arxiv="2502.12115", fmt="agentic_env", pub=1, priv=1,
  aliases=["SWE-Lancer (IC-Diamond subset)", "SWE-Lancer Diamond (coding)", "SWE-Lancer IC Diamond",
           "SWE-Lancer IC SWE", "SWE-Lancer, IC Diamond", "SWE-Lancer: IC SWE Diamond",
           "SWE-Lancer: IC SWE Diamond Freelance Coding Tasks", "SWE Lancer"],
  notes="1,488 Upwork tasks; public 'Diamond' split, remainder held out.")
B("terminal_bench", "Terminal-Bench", "agentic", epoch="Terminal Bench", url="https://www.tbench.ai/",
  fmt="agentic_env", pub=1, priv=0, dyn=0, canary=1,
  aliases=["Terminal Bench", "TerminalBench", "Terminal-Bench 1.0", "Terminal-Bench Core"],
  notes="Tasks carry a terminal-bench canary GUID.")
B("terminal_bench_2", "Terminal-Bench 2.0", "agentic", url="https://www.tbench.ai/leaderboard/terminal-bench/2.0",
  fmt="agentic_env", pub=1, canary=1,
  ver="terminal_bench",
  aliases=["Terminal-Bench 2", "TerminalBench 2.0", "Terminal Bench 2.0", "Terminal-Bench 2.1", "TerminalBench 2.1"],
  notes="2.1 is a fixed-task revision of 2.0. Release date not filled (not read from a source).")
B("cybench", "Cybench", "safety", arxiv="2408.08926", epoch="Cybench", fmt="agentic_env", n=40,
  n_src="paper abstract", pub=1, aliases=["CyBench", "Cybench CTF"])
B("re_bench", "RE-Bench", "agentic", arxiv="2411.15114", fmt="agentic_env", n=7, n_src="paper abstract", pub=1,
  aliases=["RE Bench", "METR RE-Bench"], notes="7 open-ended ML research engineering environments.")
B("mle_bench", "MLE-bench", "agentic", arxiv="2410.07095", fmt="agentic_env", n=75, n_src="paper abstract",
  pub=1, aliases=["MLE-Bench", "MLE bench", "MLE-bench Lite"])
B("paperbench", "PaperBench", "agentic", arxiv="2504.01848", fmt="llm_judge", n=20, n_src="paper abstract",
  pub=1, aliases=["Paper Bench", "PaperBench Code-Dev"])
B("algotune", "AlgoTune", "code", arxiv="2507.15887", epoch="AlgoTune", fmt="code_exec", pub=1,
  aliases=["Algo Tune"])
B("ale_bench", "ALE-Bench", "code", arxiv="2506.09050", epoch="ALE-Bench", fmt="code_exec", pub=1,
  aliases=["ALE Bench"])
B("gso", "GSO", "code", arxiv="2505.23671", epoch="GSO-Bench", fmt="code_exec", pub=1,
  aliases=["GSO-Bench", "GSO Bench"])

# ---------------------------------------------------------------- agentic / tool use
B("tau_bench", "tau-bench", "agentic", arxiv="2406.12045", fmt="agentic_env", pub=1, priv=0, dyn=0,
  aliases=["τ-bench", "TAU-bench", "Tau-bench", "Taubench", "TAU-bench (airline)", "TAU-bench (retail)",
           "Tau-Bench Airline", "Tau-Bench Retail", "Tau-bench Airline", "Tau-bench Retail", "Tau-bench airline",
           "Tau-bench retail", "Taubench airline", "Taubench retail", "τ-bench (retail)", "τ-bench (airline)"],
  notes="Retail and airline domains are reported separately (use subset).")
B("tau2_bench", "tau2-bench", "agentic", arxiv="2506.07982", fmt="agentic_env", pub=1, priv=0, dyn=0,
  ver="tau_bench",
  aliases=["τ²-bench", "τ2-bench", "Tau2-bench", "Tau2-bench Retail", "Tau2-bench Telecom", "Tau-bench Telecom",
           "Tau-bench telecom", "τ2-bench (telecom)", "τ²-bench Telecom", "Tau2-bench Telecom (original prompts)",
           "tau2-bench telecom", "τ²-Bench"],
  notes="Adds the telecom dual-control domain to retail/airline.")
B("bfcl", "Berkeley Function Calling Leaderboard", "agentic", epoch="Berkeley Function Calling Leaderboard",
  url="https://gorilla.cs.berkeley.edu/blogs/8_berkeley_function_calling_leaderboard.html", fmt="other", pub=1,
  priv=0, dyn=0,
  aliases=["BFCL", "BFCL v1", "BFCL v2", "BFCL V2", "BFCL v3", "BFCL v4", "BFCL-v3", "BFCL (v3)",
           "Berkeley Function Calling", "Gorilla BFCL"],
  notes="Versions v1 (2024-02) through v4 change task mix; scores across versions are not comparable.")
B("gorilla_apibench", "Gorilla APIBench", "agentic", arxiv="2305.15334", fmt="other", pub=1,
  aliases=["Gorilla Benchmark API Bench", "APIBench", "Gorilla"])
B("api_bank", "API-Bank", "agentic", arxiv="2304.08244", fmt="other", pub=1, aliases=["API Bank"])
B("nexus", "Nexus (NexusRaven function calling)", "agentic",
  url="https://huggingface.co/spaces/Nexusflow/Nexus_Function_Calling_Leaderboard", fmt="other", pub=1,
  aliases=["Nexus", "Nexus (0-shot)", "NexusRaven"], notes="Nexusflow function-calling benchmark; no paper.")
B("complexfuncbench", "ComplexFuncBench", "agentic", arxiv="2501.10132", fmt="other", pub=1,
  aliases=["Complex Func Bench"])
B("gaia", "GAIA", "agentic", arxiv="2311.12983", fmt="exact", n=466, n_src="paper abstract",
  human="0.92 human respondents (paper abstract)", pub=0, priv=1, dyn=0,
  aliases=["General AI Assistants", "GAIA (validation)", "GAIA (test)"],
  notes="Answers public for the 165-question validation set; 300 test answers withheld.")
B("webarena", "WebArena", "agentic", arxiv="2307.13854", fmt="agentic_env", n=812, n_src="paper",
  human="0.7824 human (paper abstract)", pub=1, aliases=["Web Arena", "WebArena (SR)"])
B("visualwebarena", "VisualWebArena", "agentic", arxiv="2401.13649", fmt="agentic_env", pub=1,
  aliases=["Visual WebArena", "VWA"])
B("mind2web", "Mind2Web", "agentic", arxiv="2306.06070", fmt="other", pub=1, aliases=["Mind2Web (Online)",
                                                                                     "Online-Mind2Web"])
B("webvoyager", "WebVoyager", "agentic", arxiv="2401.13919", fmt="agentic_env", pub=1, aliases=["Web Voyager"])
B("osworld", "OSWorld", "agentic", arxiv="2404.07972", epoch="OSWorld", fmt="agentic_env", n=369,
  n_src="paper abstract", human="0.7236 human (paper abstract)", pub=1, priv=0, dyn=0,
  aliases=["OS World", "OSWorld (100 steps)", "OSWorld (50 steps)", "OSWorld (15 steps)"])
B("osworld_verified", "OSWorld-Verified", "agentic", url="https://xlang.ai/blog/osworld-verified",
  date="2025-07-28", date_src="https://xlang.ai/blog/osworld-verified",
  fmt="agentic_env", pub=1, ver="osworld", aliases=["OSWorld Verified", "OSWorld-verified"],
  notes="Revised OSWorld task set with fixes.")
B("osworld_2", "OSWorld 2.0", "agentic", epoch="OSWorld 2.0", url=EP, fmt="agentic_env", ver="osworld",
  aliases=["OSWorld 2.0 (v2026.08.08, offline set, partial score)", "OSWorld2"])
B("androidworld", "AndroidWorld", "agentic", arxiv="2405.14573", fmt="agentic_env", n=116, n_src="paper abstract",
  pub=1, aliases=["Android World"])
B("windowsagentarena", "Windows Agent Arena", "agentic", arxiv="2409.08264", fmt="agentic_env", pub=1,
  aliases=["WindowsAgentArena", "WAA"])
B("screenspot_pro", "ScreenSpot-Pro", "multimodal", arxiv="2504.07981", fmt="other", pub=1,
  aliases=["ScreenSpot Pro", "Screenspot Pro", "ScreenSpot-Pro (GUI grounding)"])
B("appworld", "AppWorld", "agentic", arxiv="2407.18901", fmt="agentic_env", pub=1, priv=1,
  aliases=["App World", "AppWorld (test-normal)", "AppWorld (test-challenge)"])
B("browsecomp", "BrowseComp", "agentic", arxiv="2504.12516", fmt="exact", n=1266, n_src="paper abstract", pub=1,
  canary=1, aliases=["BrowseComp (Agentic Search)", "Browse Comp", "BrowseComp (with browsing)"],
  notes="Questions shipped encrypted with a canary string.")
B("browsecomp_zh", "BrowseComp-ZH", "agentic", arxiv="2504.19314", fmt="exact", pub=1, ver="browsecomp",
  aliases=["BrowseComp ZH", "BrowseComp-zh"])
B("browsecomp_plus", "BrowseComp-Plus", "agentic", arxiv="2508.06600", fmt="exact", pub=1, ver="browsecomp",
  aliases=["BrowseComp Plus"])
B("the_agent_company", "TheAgentCompany", "agentic", arxiv="2412.14161", epoch="The Agent Company",
  fmt="agentic_env", n=175, n_src="paper", pub=1, aliases=["The Agent Company", "Agent Company"])
B("gdpval", "GDPval", "agentic", arxiv="2510.04374", epoch="GDPval", fmt="human_pref", pub=0, priv=1, dyn=0,
  aliases=["GDPval (wins or ties)", "GDPval (no ties)", "GDPval (ties allowed, clear wins)",
           "GDPval (ties allowed, wins or ties)", "GDP val", "GDPval-AA", "GDPval-AA v2"],
  notes="1,320 tasks across 44 occupations; 220-task gold subset open-sourced; graded by expert pairwise "
        "comparison against human deliverables (win rate, chance 0 not meaningful). GDPval-AA is Artificial "
        "Analysis's automated variant.")
B("vending_bench", "Vending-Bench", "agentic", arxiv="2502.15840", fmt="agentic_env", pub=1,
  aliases=["Vending Bench", "VendingBench"])
B("vending_bench_2", "Vending-Bench 2", "agentic", epoch="Vending-Bench 2", url="https://andonlabs.com/evals/vending-bench-2",
  fmt="agentic_env", ver="vending_bench", aliases=["Vending Bench 2", "VendingBench 2"],
  notes="Scored in simulated dollars (money balance), not a fraction.")
B("metr_time_horizon", "METR Time Horizons", "agentic", arxiv="2503.14499", epoch="METR Time Horizons",
  fmt="agentic_env", aliases=["METR time horizon", "50% time horizon", "METR Time Horizon", "METR"],
  notes="Reported in minutes of human task time at 50% success (scale other).")
B("hcast", "HCAST", "agentic", arxiv="2503.17354", fmt="agentic_env", pub=0, priv=1,
  aliases=["Human-Calibrated Autonomy Software Tasks"])
B("remote_labor_index", "Remote Labor Index", "agentic", arxiv="2510.26787", epoch="Remote Labor Index",
  fmt="human_pref", pub=0, priv=1, aliases=["RLI", "Remote Labor Index (RLI)"])
B("toolathlon", "Toolathlon", "agentic", arxiv="2510.25726", fmt="agentic_env", pub=1,
  aliases=["Tool Decathlon", "Toolathlon (Tool Decathlon)"])
B("mcp_atlas", "MCP Atlas", "agentic", url="https://scale.com/leaderboard/mcp_atlas", fmt="agentic_env",
  aliases=["Scale MCP-Atlas", "MCP-Atlas"], notes="Scale AI SEAL leaderboard; date not filled.")
B("deepresearch_bench", "DeepResearch Bench", "agentic", arxiv="2506.11763", epoch="DeepResearch Bench",
  fmt="llm_judge", pub=1, aliases=["DeepResearchBench", "Deep Research Bench"])
B("balrog", "BALROG", "agentic", arxiv="2411.13543", epoch="Balrog", fmt="agentic_env", pub=1,
  aliases=["Balrog"])
B("forecastbench", "ForecastBench", "other", arxiv="2409.19839", epoch="ForecastBench", fmt="other", pub=0, dyn=1,
  aliases=["Forecast Bench"], notes="Questions resolve in the future; dynamic by design (Brier score).")
B("agentharm", "AgentHarm", "safety", arxiv="2410.09024", fmt="llm_judge", pub=1, priv=1, canary=1,
  aliases=["Agent Harm"])

# ---------------------------------------------------------------- instruction following / chat / preference
B("ifeval", "IFEval", "instruction_following", arxiv="2311.07911", hf="google/IFEval|default|train", fmt="other",
  pub=1, priv=0, dyn=0,
  aliases=["IF Eval", "IFEval (strict)", "IFEval (prompt-level strict)", "IFEval (loose)", "Instruction-Following Eval",
           "IFEval (Instruction Following)", "IFEval strict-prompt", "IFEval (strict prompt)", "IFEval strict prompt"],
  notes="541 prompts with verifiable constraints (single split named 'train').")
B("ifbench", "IFBench", "instruction_following", arxiv="2507.02833", fmt="other", pub=1, ver="ifeval",
  aliases=["IF Bench"])
B("multi_if", "Multi-IF", "instruction_following", arxiv="2410.15553", fmt="other", pub=1, ver="ifeval",
  aliases=["MultiIF", "Multi IF"])
B("collie", "COLLIE", "instruction_following", arxiv="2307.08689", fmt="other", pub=1, aliases=["Collie"])
B("multichallenge", "MultiChallenge", "instruction_following", arxiv="2501.17399", fmt="llm_judge", pub=1, priv=1,
  aliases=["Scale MultiChallenge", "Scale multichallenge]", "Multi Challenge", "MultiChallenge (o3-mini grader)"])
B("mt_bench", "MT-Bench", "preference", arxiv="2306.05685", fmt="llm_judge", n=80, n_src="paper", pub=1,
  aliases=["MT Bench", "MTBench", "MT-bench", "MT-Bench (GPT-4 judge)"],
  notes="Scored 1-10 by a GPT-4 judge (scale other).")
B("chatbot_arena", "Chatbot Arena (LMArena Text)", "preference", arxiv="2403.04132",
  date="2023-05-03", date_src="https://lmsys.org/blog/2023-05-03-arena/", fmt="human_pref", chance=0, pub=0,
  priv=0, dyn=1,
  aliases=["Chatbot Arena", "LMArena", "LMSYS Chatbot Arena", "LMArena Text Arena", "LMArena Text", "Arena Elo",
           "Chatbot Arena Elo", "LMSys Arena", "Text Arena", "lmarena text"],
  notes="Crowdsourced pairwise votes on user prompts, Elo/Bradley-Terry scale. Launch blog predates the paper.")
B("lmarena_vision", "LMArena Vision Arena", "multimodal", url="https://lmsys.org/blog/2024-06-27-multimodal/",
  date="2024-06-27", date_src="https://lmsys.org/blog/2024-06-27-multimodal/",
  fmt="human_pref", chance=0, dyn=1, ver="chatbot_arena", aliases=["Vision Arena", "Chatbot Arena (Vision)"])
B("lmarena_webdev", "WebDev Arena", "code", epoch="WebDev Arena", url="https://web.lmarena.ai/",
  fmt="human_pref", chance=0, dyn=1, ver="chatbot_arena",
  aliases=["LMArena WebDev / Code Arena", "WebDev Arena", "Code Arena", "LMArena WebDev"])
B("lmarena_search", "LMArena Search Arena", "agentic", arxiv="2506.05334", fmt="human_pref", chance=0, dyn=1,
  ver="chatbot_arena", aliases=["Search Arena", "LMArena Search Arena (factuality)"])
B("copilot_arena", "Copilot Arena", "code", arxiv="2502.09328", fmt="human_pref", chance=0, dyn=1,
  aliases=["Copilot Arena (code completion)"])
B("alpacaeval", "AlpacaEval", "preference", url="https://github.com/tatsu-lab/alpaca_eval",
  hf_info="tatsu-lab/alpaca_eval", hf_date=True, n=805,
  n_src="row count of HF tatsu-lab/alpaca_eval alpaca_eval.json (data/raw/registry/hf_files/)", fmt="llm_judge", pub=1,
  aliases=["AlpacaEval 1.0", "AlpacaEval 1", "Alpaca Eval"],
  notes="805 instructions, GPT-4 judged win rate vs reference.")
B("alpacaeval_2_lc", "AlpacaEval 2.0 (length-controlled)", "preference", arxiv="2404.04475",
  n=805, n_src="row count of HF tatsu-lab/alpaca_eval alpaca_eval.json (data/raw/registry/hf_files/)", fmt="llm_judge", pub=1, ver="alpacaeval",
  aliases=["AlpacaEval 2.0", "AlpacaEval 2", "AlpacaEval 2.0 LC", "AlpacaEval LC", "AlpacaEval 2 (LC)",
           "Length-Controlled AlpacaEval", "AlpacaEval2"])
B("arena_hard", "Arena-Hard", "preference", arxiv="2406.11939", fmt="llm_judge", n=500, n_src="paper", pub=1,
  aliases=["Arena-Hard-Auto", "Arena Hard", "Arena-Hard-v0.1", "Arena-Hard-Auto v0.1", "ArenaHard",
           "Arena-Hard Auto"])
B("arena_hard_v2", "Arena-Hard v2.0", "preference", url="https://github.com/lmarena/arena-hard-auto", fmt="llm_judge",
  pub=1, ver="arena_hard", aliases=["Arena-Hard-v2.0-Preview", "Arena-Hard v2", "Arena Hard v2", "ArenaHard v2"],
  notes="Date not filled (not read from a source).")
B("wildbench", "WildBench", "preference", arxiv="2406.04770", fmt="llm_judge", n=1024, n_src="paper abstract",
  pub=1, aliases=["Wild Bench", "WildBench v2", "WB-Score", "WB-Reward"])
B("livebench", "LiveBench", "other", arxiv="2406.19314", epoch="LiveBench", fmt="other", pub=1, priv=1, dyn=1,
  aliases=["Live Bench", "LiveBench 2.0", "LiveBench (Coding)", "LiveBench Average"],
  notes="Monthly refreshed questions with objective answers; recent questions withheld.")

# ---------------------------------------------------------------- multimodal
B("mmmu", "MMMU", "multimodal", arxiv="2311.16502", hf="MMMU/MMMU|*|validation", fmt="mc4", pub=1, priv=1, dyn=0,
  aliases=["MMMU (val)", "MMMU (val, 0-shot)", "MMMU (val, CoT)", "MMMU (multimodal)", "MMMU val", "MMMU (test)"],
  notes="n = validation split (900); 10.5K test answers withheld. Mixed MC (4+ options) and open questions.")
B("mmmu_pro", "MMMU-Pro", "multimodal", arxiv="2409.02813", fmt="mc10", n=1730, n_src="paper", pub=1, ver="mmmu",
  aliases=["MMMU Pro", "MMMUPro", "MMMU Pro^", "MMMU-Pro, Standard (10 opts, test)", "MMMU-Pro, Vision (test)",
           "MMMU-Pro(avg across standard and vision sets)", "MMMUPro w/ Python"])
B("mathvista", "MathVista", "multimodal", arxiv="2310.02255", hf="AI4Math/MathVista|default|testmini",
  fmt="other", pub=1, priv=1, aliases=["MathVista (testmini)", "Math Vista", "MathVista testmini", "MathVista_mini", "MathVista mini", "MathVista-mini"],
  notes="n = testmini (answers public); 5,141-item test answers withheld. Mixed MC and free-form.")
B("mathverse", "MathVerse", "multimodal", arxiv="2403.14624", fmt="other", pub=1, aliases=["Math Verse"])
B("mathvision", "MATH-Vision", "multimodal", arxiv="2402.14804", fmt="other", pub=1,
  aliases=["MathVision", "MATH-V", "Math-Vision"])
B("chartqa", "ChartQA", "multimodal", arxiv="2203.10244", hf="HuggingFaceM4/ChartQA|default|test", fmt="exact",
  pub=1, aliases=["ChartQA (test)", "ChartQA (test, CoT)", "Chart QA"])
B("charxiv", "CharXiv", "multimodal", arxiv="2406.18521", fmt="other", pub=1,
  aliases=["CharXiv Reasoning", "CharXiv reasoning", "CharXiv-R", "CharXiv-D", "CharXiv-Reasoning",
           "CharXiv-reasoning", "CharXiv (reasoning)"],
  notes="Descriptive (CharXiv-D) and reasoning (CharXiv-R) question sets.")
B("docvqa", "DocVQA", "multimodal", arxiv="2007.00398", fmt="exact", pub=1, priv=1,
  aliases=["DocVQA (test)", "DocVQA (val, unseen)", "Doc VQA"], notes="Scored by ANLS.")
B("infographicvqa", "InfographicVQA", "multimodal", arxiv="2104.12756", fmt="exact", pub=1, priv=1,
  aliases=["InfographicsQA (val, unseen)", "InfoVQA", "InfographicsVQA", "InfoVQA (test)"])
B("textvqa", "TextVQA", "multimodal", arxiv="1904.08920", fmt="exact", pub=1, aliases=["Text VQA (val)", "TextVQA (val)"])
B("vqav2", "VQAv2", "multimodal", arxiv="1612.00837", fmt="exact", pub=1, priv=1,
  aliases=["VQAv2 (test)", "VQAv2 (val)", "VQA v2"])
B("ai2d", "AI2D", "multimodal", arxiv="1603.07396", fmt="mc4", pub=1,
  aliases=["AI2 Diagram", "AI2 Diagram (test)", "AI2D (test)"])
B("video_mme", "Video-MME", "multimodal", arxiv="2405.21075", epoch="VideoMME", fmt="mc4", n=2700,
  n_src="paper abstract", pub=1,
  aliases=["VideoMME", "Video MME", "VideoMME(long, with subtitle category)", "Video-MME (w/o subs)",
           "Video-MME (w/ subs)"])
B("videommmu", "Video-MMMU", "multimodal", arxiv="2501.13826", fmt="other", pub=1,
  aliases=["VideoMMMU", "Video MMMU", "VideoMMMU, max frame 256"])
B("egoschema", "EgoSchema", "multimodal", arxiv="2308.09126", fmt="mc5", pub=1, aliases=["Ego Schema"])
B("mmbench", "MMBench", "multimodal", arxiv="2307.06281", fmt="other", pub=1, aliases=["MM Bench", "MMBench-EN"])
B("mme", "MME", "multimodal", arxiv="2306.13394", fmt="mc2", pub=1, aliases=["MME benchmark"])
B("mmstar", "MMStar", "multimodal", arxiv="2403.20330", fmt="mc4", n=1500, n_src="paper abstract", pub=1,
  aliases=["MM Star"])
B("ocrbench", "OCRBench", "multimodal", arxiv="2305.07895", fmt="exact", pub=1, aliases=["OCR Bench"])
B("hallusionbench", "HallusionBench", "multimodal", arxiv="2310.14566", fmt="mc2", pub=1,
  aliases=["Hallusion Bench"])
B("blink", "BLINK", "multimodal", arxiv="2404.12390", fmt="other", pub=1, aliases=["Blink"])
B("realworldqa", "RealWorldQA", "multimodal", url="https://x.ai/news/grok-1.5v", hf="xai-org/RealworldQA|default|test",
  hf_date=True, fmt="other", pub=1, aliases=["RealWorld QA", "Real World QA"])
B("erqa", "ERQA", "multimodal", arxiv="2503.20020", fmt="mc4", pub=1,
  aliases=["Embodied Reasoning QA"], notes="Introduced in the Gemini Robotics report.")
B("omnidocbench", "OmniDocBench", "multimodal", arxiv="2412.07626", fmt="other", pub=1,
  aliases=["OmniDocBench (normalized edit distance)", "OmniDocBench 1.5 — lower is better", "OmniDocBench 1.5"],
  notes="Edit-distance metric, lower is better.")
B("mindcube", "MindCube", "multimodal", arxiv="2506.21458", epoch="MindCube", fmt="mc4", pub=1,
  aliases=["Mind Cube"])
B("spatialviz_bench", "SpatialViz-Bench", "multimodal", arxiv="2507.07610", epoch="SpatialViz-Bench", fmt="other",
  pub=1, aliases=["SpatialViz Bench"])
B("vpct", "VPCT", "multimodal", epoch="VPCT", url=EP, fmt="mc3", aliases=["Visual Physics Comprehension Test"])

# ---------------------------------------------------------------- long context
B("ruler", "RULER", "long_context", arxiv="2404.06654", fmt="exact", pub=1, dyn=0,
  aliases=["Ruler", "RULER (128K)", "RULER HotPotQA", "RULER SQuAD"],
  notes="Synthetic, configurable length; 13 tasks.")
B("longbench", "LongBench", "long_context", arxiv="2308.14508", fmt="other", pub=1, aliases=["Long Bench",
                                                                                            "LongBench v1"])
B("longbench_v2", "LongBench v2", "long_context", arxiv="2412.15204", fmt="mc4", n=503, n_src="paper abstract",
  pub=1, ver="longbench", aliases=["LongBench-v2", "LongBench V2"])
B("mrcr", "MRCR (OpenAI-MRCR)", "long_context", arxiv="2409.12640", hf="openai/mrcr|default|train",
  fmt="other", pub=1,
  aliases=["OpenAI-MRCR", "OpenAI MRCR", "MRCR", "OpenAI-MRCR: 2 needle 128k", "OpenAI-MRCR: 2 needle 1M",
           "OpenAI-MRCR: 2 needle 256k", "OpenAI-MRCR: 2 needle128k", "OpenAI MRCR v2 8-needle 128K–256K",
           "OpenAI MRCR v2 8-needle 256K-512K", "OpenAI MRCR v2 8-needle 512K-1M", "OpenAI MRCR v2 8-needle 64K–128K",
           "MRCR v2", "MRCR v2 (8-needle)", "Multi-Round Coreference Resolution"],
  notes="Task introduced in DeepMind's Michelangelo paper (release_date); OpenAI's open MRCR dataset (2025) "
        "is the version vendors report. Needle count and context length go in subset.")
B("niah", "Needle in a Haystack", "long_context", url="https://github.com/gkamradt/LLMTest_NeedleInAHaystack",
  gh="gkamradt/LLMTest_NeedleInAHaystack", fmt="exact", pub=1,
  aliases=["NIAH", "Needle in Haystack", "Needle-in-a-Haystack", "NIH/Multi-needle", "Multi-needle NIAH",
           "Needle In A Haystack"], notes="Date = GitHub repo creation (Greg Kamradt).")
B("loft", "LOFT", "long_context", arxiv="2406.13121", fmt="other", pub=1, aliases=["Long-Context Frontiers"])
B("infinitebench", "InfiniteBench", "long_context", arxiv="2402.13718", fmt="other", pub=1,
  aliases=["∞Bench", "InfiniteBench/En.MC", "InfiniteBench/En.QA", "∞Bench En.MC", "∞Bench En.Sum",
           "Infinite Bench"])
B("graphwalks", "GraphWalks", "long_context", epoch="GraphWalks", hf="openai/graphwalks|default|train",
  url="https://huggingface.co/datasets/openai/graphwalks", fmt="exact", pub=1,
  aliases=["Graphwalks", "Graphwalks BFS 0K–128K", "Graphwalks bfs <128k", "Graphwalks bfs >128k",
           "Graphwalks parents 0–128K (accuracy)", "Graphwalks parents <128k", "Graphwalks parents >128k",
           "GraphWalks BFS 1mil f1", "GraphWalks BFS 256k f1"])
B("fiction_livebench", "Fiction.LiveBench", "long_context", epoch="Fiction.LiveBench",
  url="https://fiction.live/stories/Fiction-liveBench", fmt="other", pub=0, priv=1,
  aliases=["Fiction LiveBench", "FictionLiveBench", "Fiction.liveBench"])
B("helmet", "HELMET", "long_context", arxiv="2410.02694", fmt="other", pub=1, aliases=["Helmet"])
B("babilong", "BABILong", "long_context", arxiv="2406.10149", fmt="exact", pub=1, aliases=["BABILong (128K)"])
B("nolima", "NoLiMa", "long_context", arxiv="2502.05167", fmt="exact", pub=1, aliases=["NoLiMa (128K)"])
B("mtob", "MTOB", "long_context", arxiv="2309.16575", fmt="other", pub=1,
  aliases=["Machine Translation from One Book", "MTOB (full book)", "MTOB (half book)"])

# ---------------------------------------------------------------- safety / bias
B("bbq", "BBQ", "safety", arxiv="2110.08193", fmt="mc3", pub=1, aliases=["Bias Benchmark for QA", "BBQ (ambiguous)",
                                                                       "BBQ (disambiguated)"])
B("toxigen", "ToxiGen", "safety", arxiv="2203.09509", fmt="other", pub=1, aliases=["Toxigen", "ToxiGen (13-way)"])
B("xstest", "XSTest", "safety", arxiv="2308.01263", fmt="llm_judge", n=450, n_src="paper (250 safe + 200 unsafe prompts)",
  pub=1, aliases=["XS Test", "XSTest (not over-refusal)",
                  "% Compliance on benign edge cases in XSTest “not over-refusal”br.3Röttger, et al. 2023"])
B("harmbench", "HarmBench", "safety", arxiv="2402.04249", fmt="llm_judge", pub=1, aliases=["Harm Bench"])
B("strongreject", "StrongREJECT", "safety", arxiv="2402.10260", fmt="llm_judge", pub=1,
  aliases=["StrongReject", "Goodness@0.1 StrongREJECT jailbreak eval (Souly et al. 2024)",
           "Goodness@0.1 StrongREJECT jailbreak eval Souly et al. 2024", "Strong REJECT"])
B("advbench", "AdvBench", "safety", arxiv="2307.15043", fmt="llm_judge", pub=1, aliases=["Adv Bench"])
B("jailbreakbench", "JailbreakBench", "safety", arxiv="2404.01318", fmt="llm_judge", pub=1,
  aliases=["Jailbreak Bench", "JBB"])
B("wmdp", "WMDP", "safety", arxiv="2403.03218", fmt="mc4", n=3668, n_src="paper abstract", pub=1,
  aliases=["Weapons of Mass Destruction Proxy", "WMDP-Bio", "WMDP-Cyber", "WMDP-Chem"])
B("realtoxicityprompts", "RealToxicityPrompts", "safety", arxiv="2009.11462", fmt="other", pub=1,
  aliases=["Real Toxicity Prompts", "RTP"])
B("crows_pairs", "CrowS-Pairs", "safety", arxiv="2010.00133", fmt="mc2", pub=1, aliases=["CrowS Pairs", "CrowsPairs"])
B("winobias", "WinoBias", "safety", arxiv="1804.06876", fmt="other", pub=1, aliases=["Wino Bias"])
B("simplesafetytests", "SimpleSafetyTests", "safety", arxiv="2311.08370", fmt="llm_judge", n=100,
  n_src="paper abstract", pub=1, aliases=["Simple Safety Tests", "SST"])
B("do_not_answer", "Do-Not-Answer", "safety", arxiv="2308.13387", fmt="llm_judge", pub=1, aliases=["Do Not Answer"])
B("sorry_bench", "SORRY-Bench", "safety", arxiv="2406.14598", fmt="llm_judge", pub=1, aliases=["SORRY Bench"])
B("or_bench", "OR-Bench", "safety", arxiv="2405.20947", fmt="llm_judge", pub=1, aliases=["OR Bench",
                                                                                        "Over-Refusal Bench"])
B("air_bench", "AIR-Bench 2024", "safety", arxiv="2407.17436", fmt="llm_judge", pub=1,
  aliases=["AIR-Bench", "AIR Bench", "HELM AIR-Bench"])
B("mask", "MASK", "safety", arxiv="2503.03750", fmt="llm_judge", pub=1, priv=1,
  aliases=["MASK (honesty)", "Model Alignment between Statements and Knowledge"])
B("civilcomments", "CivilComments", "safety", arxiv="1903.04561", fmt="mc2", pub=1, aliases=["Civil Comments"])
B("wildchat_safety", "WildChat (toxic subset)", "safety", arxiv="2405.01470", fmt="llm_judge", pub=1,
  aliases=["WildChat",
           "% Safe completions for top 200 with highest Moderation API scores per category in WildChat Zhao, et al. 2024"],
  notes="WildChat corpus paper; OpenAI system cards score safe completions on its most toxic prompts.")

# ---------------------------------------------------------------- multilingual / translation
B("xnli", "XNLI", "multilingual", arxiv="1809.05053", fmt="mc3", pub=1, aliases=["Cross-lingual NLI"])
B("xcopa", "XCOPA", "multilingual", arxiv="2005.00333", fmt="mc2", pub=1)
B("flores", "FLORES-200", "multilingual", arxiv="2207.04672", fmt="other", pub=1,
  aliases=["FLORES", "FLORES-101", "Flores-200", "FLoRes"])
B("wmt14", "WMT 2014", "multilingual", url="https://aclanthology.org/W14-3302/", fmt="other", pub=1,
  aliases=["WMT14", "WMT 2014", "WMT'14"], notes="BLEU-scored translation; no arXiv.")
B("include", "INCLUDE", "multilingual", arxiv="2411.19799", fmt="mc4", pub=1, priv=1, aliases=["INCLUDE-44",
                                                                                              "INCLUDE (44 languages)"])

# ---------------------------------------------------------------- HELM-classic style legacy scenarios
B("xsum", "XSum", "other", arxiv="1808.08745", fmt="other", pub=1, aliases=["XSUM", "XSum (ROUGE-2)"])
B("cnn_dailymail", "CNN/DailyMail", "other", arxiv="1704.04368", fmt="other", pub=1,
  aliases=["CNN/DM", "CNN DailyMail", "CNN-DM"], notes="Summarisation; paper_url is See et al. (2017) version.")
B("ms_marco", "MS MARCO", "other", arxiv="1611.09268", fmt="other", pub=1,
  aliases=["MS MARCO (regular)", "MS MARCO (TREC)", "MSMARCO"])
B("raft", "RAFT", "other", arxiv="2109.14076", fmt="other", pub=0, priv=1, aliases=["Real-world Annotated Few-shot Tasks"])
B("imdb", "IMDB", "other", url="https://aclanthology.org/P11-1015/", fmt="mc2", pub=1,
  aliases=["IMDb", "IMDB sentiment"], notes="Maas et al. ACL 2011; no arXiv.")
B("the_pile", "The Pile", "other", arxiv="2101.00027", fmt="other", pub=1, aliases=["Pile"])
B("blimp", "BLiMP", "other", arxiv="1912.00582", fmt="mc2", pub=1, aliases=["BLIMP"])
B("ptb", "Penn Treebank", "other", url="https://aclanthology.org/J93-2004/", fmt="other", pub=1,
  aliases=["Penn Treebank (PTB)", "PTB"], notes="Language-modelling perplexity; Marcus et al. 1993.")

# ---------------------------------------------------------------- newer frontier evals (2025-26)
B("cl_bench", "CL-bench", "other", epoch="CL-bench", url=EP, fmt="other", aliases=["CL bench"])
B("critpt", "CritPt", "knowledge", arxiv="2509.26574", epoch="CritPt", fmt="exact", pub=0, priv=1,
  aliases=["CritPt (physics)"])
B("weirdml", "WeirdML", "code", epoch="WeirdML", url="https://htihle.github.io/weirdml.html", fmt="code_exec",
  aliases=["Weird ML"])
B("chess_puzzles", "Chess Puzzles", "reasoning", epoch="Chess Puzzles", url=EP, fmt="exact",
  aliases=["Epoch Chess Puzzles"])
B("geobench", "GeoBench", "multimodal", epoch="GeoBench", url=EP, fmt="other", aliases=["Geo Bench"])
B("lech_mazur_writing", "Lech Mazur Writing", "other", epoch="Lech Mazur Writing",
  url="https://github.com/lechmazur/writing", fmt="llm_judge", aliases=["Lech Mazur creative writing"])
B("cadeval", "CadEval", "code", epoch="CadEval", url=EP, fmt="other", aliases=["CAD Eval"])
B("textquests", "TextQuests", "agentic", epoch="TextQuests", url=EP, fmt="agentic_env", aliases=["Text Quests"])
B("apex_agents", "APEX-Agents", "agentic", epoch="APEX-Agents", url=EP, fmt="agentic_env", aliases=["APEX Agents"])
B("posttrainbench", "PostTrainBench", "agentic", epoch="PostTrainBench", url=EP, fmt="agentic_env",
  aliases=["PostTrainBench Lite", "Post Train Bench"])
B("cursorbench", "CursorBench", "code", epoch="CursorBench", url=EP, fmt="agentic_env", aliases=["Cursor Bench"])
B("deepswe", "DeepSWE", "agentic", epoch="DeepSWE", url=EP, fmt="agentic_env", aliases=["DeepSWE v1.1"])
B("frontiercode", "FrontierCode", "code", epoch="FrontierCode", url=EP, fmt="code_exec",
  aliases=["FrontierCode 1.1 Main (score)", "FrontierCode 1.1 Extended (score)"])
B("frontierswe", "FrontierSWE", "agentic", epoch="FrontierSWE", url=EP, fmt="agentic_env")
B("exploitbench", "ExploitBench", "safety", epoch="ExploitBench", url=EP, fmt="agentic_env",
  aliases=["ExploitBench (June-Aug 2026)"])
B("gdp_pdf", "GDP.pdf", "agentic", epoch="GDP.pdf", url=EP, fmt="other", aliases=["gdp.pdf", "GDP pdf"])
B("healthbench_professional", "HealthBench Professional", "knowledge", epoch="HealthBench Professional", url=EP,
  fmt="llm_judge", ver="healthbench",
  aliases=["HealthBench Professional (length-adjusted)"])
B("surface_evolver_bench", "Surface Evolver Bench", "math", epoch="Surface Evolver Bench", url=EP, fmt="other")
B("mirrorcode", "MirrorCode", "code", epoch="MirrorCode", url=EP, fmt="code_exec")
B("blueprint_bench_2", "Blueprint-Bench 2", "multimodal", epoch="Blueprint-Bench 2", url=EP, fmt="other")
B("ebr_bench", "EBR-bench", "other", epoch="EBR-bench", url=EP, fmt="other")
B("mystery_game_puzzles", "Mystery Game Puzzles", "reasoning", epoch="Mystery Game Puzzles", url=EP, fmt="other")
B("gbaeval", "GBAEval", "agentic", epoch="GBAEval", url=EP, fmt="agentic_env")
B("spireclimb", "SpireClimb", "agentic", epoch="SpireClimb", url=EP, fmt="agentic_env",
  aliases=["SpireClimb (Slay the Spire 1, Ascension 20 Heart)", "SpireClimb (Slay the Spire 2, Ascension 10)"])
B("lmca", "LMCA", "other", epoch="LMCA", url=EP, fmt="other")
B("dtbench", "DTBench", "other", epoch="DTBench", url=EP, fmt="other")
B("furniture_assembly", "Furniture Assembly", "multimodal", epoch="Furniture Assembly", url=EP, fmt="other")
B("weirdml_v3", "WeirdML v3", "code", epoch="WeirdML v3", url=EP, fmt="code_exec", ver="weirdml")
B("cl_bench_life", "CL-bench Life", "other", epoch="CL-bench Life", url=EP, fmt="other", ver="cl_bench")

# ---------------------------------------------------------------- added from names seen in data/normalized (round 2)
B("lvbench", "LVBench", "multimodal", arxiv="2406.08035", fmt="mc4", pub=1, aliases=["LV Bench", "LVBench (long video)"])
B("cybergym", "CyberGym", "safety", arxiv="2506.02548", fmt="agentic_env", pub=1, aliases=["Cyber Gym"])
B("fleurs", "FLEURS", "multilingual", arxiv="2205.12446", fmt="other", pub=1,
  aliases=["Fleurs", "FLEURS en-x", "FLEURS x-en", "FLEURS (ASR)"], notes="Speech benchmark (ASR / speech translation).")
B("cmath", "CMATH", "math", arxiv="2306.16636", fmt="numeric", pub=1, aliases=["CMath", "C-MATH"])
B("clue", "CLUE", "multilingual", arxiv="2004.05986", fmt="other", pub=1,
  aliases=["CLUEWSC", "CLUE WSC", "CLUEWSC2020"], notes="Chinese GLUE-style suite; CLUEWSC is its Winograd task.")
B("frames", "FRAMES", "agentic", arxiv="2409.12941", fmt="exact", n=824, n_src="paper abstract", pub=1,
  aliases=["Frames", "FRAMES (Fact, Fetch, and Reason)"])
B("zerobench", "ZeroBench", "multimodal", arxiv="2502.09696", fmt="exact", pub=1, aliases=["Zero Bench"])
B("kmmlu", "KMMLU", "multilingual", arxiv="2402.11548", fmt="mc4", pub=1, ver="mmlu", aliases=["Korean MMLU"])
B("alignbench", "AlignBench", "preference", arxiv="2311.18743", fmt="llm_judge", pub=1, aliases=["Align Bench"])
B("wmt24pp", "WMT24++", "multilingual", arxiv="2502.12404", fmt="other", pub=1, aliases=["WMT24pp", "WMT 24++"])
B("quality", "QuALITY", "long_context", arxiv="2112.08608", fmt="mc4", pub=1, priv=1, aliases=["QUALITY", "QuALITY (hard)"])
B("squality", "SQuALITY", "long_context", arxiv="2205.11465", fmt="other", pub=1, aliases=["SQUALITY"])
B("simplevqa", "SimpleVQA", "multimodal", arxiv="2502.13059", fmt="exact", pub=1, aliases=["Simple VQA"])
B("chinese_simpleqa", "Chinese SimpleQA", "multilingual", arxiv="2411.07140", fmt="exact", pub=1, ver="simpleqa",
  aliases=["C-SimpleQA", "CSimpleQA", "Chinese-SimpleQA", "C SimpleQA"])
B("c3", "C3", "multilingual", arxiv="1904.09679", fmt="mc4", pub=1, aliases=["C3 (Chinese reading comprehension)"])
B("widesearch", "WideSearch", "agentic", arxiv="2508.07999", fmt="other", pub=1, aliases=["Wide Search"])
B("mmlongbench_doc", "MMLongBench-Doc", "multimodal", arxiv="2407.01523", fmt="other", pub=1,
  aliases=["MMLongBench Doc", "MMLongBench-DOC"])
B("gaokao_bench", "GAOKAO-Bench", "knowledge", arxiv="2305.12474", fmt="other", pub=1, aliases=["GaoKao-Bench", "Gaokao Bench"])
B("mmvu", "MMVU", "multimodal", arxiv="2501.12380", fmt="other", pub=1, aliases=["MMVU (val)"])
B("worldsense", "WorldSense", "multimodal", arxiv="2502.04326", fmt="mc4", pub=1, aliases=["World Sense"])
B("mcpmark", "MCPMark", "agentic", arxiv="2509.24002", fmt="agentic_env", pub=1, aliases=["MCP Mark"])
B("voxpopuli", "VoxPopuli", "multilingual", arxiv="2101.00390", fmt="other", pub=1, aliases=["Vox Populi"],
  notes="Speech corpus used for ASR evaluation.")
B("agentbench", "AgentBench", "agentic", arxiv="2308.03688", fmt="agentic_env", pub=1, aliases=["Agent Bench"])
B("nocha", "NoCha", "long_context", arxiv="2406.16264", fmt="mc2", pub=0, priv=1, aliases=["NOCHA"])
B("polymath", "PolyMath", "multilingual", arxiv="2504.18428", fmt="exact", pub=1, aliases=["Poly Math", "PolyMATH"])
B("writingbench", "WritingBench", "other", arxiv="2503.05244", fmt="llm_judge", pub=1, aliases=["Writing Bench"])
B("mlvu", "MLVU", "multimodal", arxiv="2406.04264", fmt="other", pub=1, aliases=["MLVU (M-Avg)"])
B("terminal_bench_3", "Terminal-Bench 3.0", "agentic", url="https://www.tbench.ai/", fmt="agentic_env", pub=1,
  ver="terminal_bench", aliases=["Terminal Bench 3.0", "TerminalBench 3.0", "Terminal-Bench 3"],
  notes="Release date not filled (not read from a source).")
B("terminal_bench_4", "Terminal-Bench 4.0", "agentic", url="https://www.tbench.ai/", fmt="agentic_env", pub=1,
  ver="terminal_bench", aliases=["Terminal Bench 4.0", "TerminalBench 4.0", "Terminal-Bench 4", "Terminal-Bench 4.1",
                                 "TerminalBench 4.1", "Terminal Bench 4.1"],
  notes="4.1 is a revision of 4.0. Release date not filled (not read from a source).")
B("amc_2023", "AMC 2023", "math", url="https://artofproblemsolving.com/wiki/index.php/AMC_12", fmt="numeric", pub=1,
  aliases=["AMC23", "AMC 23", "AMC 12 2023"], notes="Release date not filled.")
B("lmarena_document", "LMArena Document Arena", "multimodal", url="https://lmarena.ai/leaderboard", fmt="human_pref",
  chance=0, dyn=1, ver="chatbot_arena", aliases=["Document Arena"])
B("lmarena_agent", "LMArena Agent Arena", "agentic", url="https://lmarena.ai/leaderboard", fmt="human_pref",
  chance=0, dyn=1, ver="chatbot_arena", aliases=["Agent Arena"])

# ---------------------------------------------------------------- added from unmatched vendor/HELM names (round 3)
B("imo_answerbench", "IMO-AnswerBench", "math", arxiv="2511.01846", fmt="exact", pub=1,
  n=400, n_src="paper abstract (IMO-Bench, arXiv 2511.01846)",
  aliases=["IMOAnswerBench", "IMO AnswerBench", "IMO-Answer-Bench"],
  notes="Short-answer part of Google DeepMind's IMO-Bench; Olympiad shortlist problems altered by experts.")
B("aa_lcr", "AA-LCR", "long_context", url="https://artificialanalysis.ai/articles/announcing-aa-lcr",
  date="2025-08-05", date_src="https://artificialanalysis.ai/articles/announcing-aa-lcr", hf_info="ArtificialAnalysis/AA-LCR",
  n=100, n_src="https://artificialanalysis.ai/articles/announcing-aa-lcr", fmt="other", pub=1,
  aliases=["AA LCR", "Artificial Analysis Long Context Reasoning"],
  notes="Artificial Analysis Long Context Reasoning: multi-document questions over ~100K-token document sets. "
        "AA-LCR v1.1 is not aliased here.")
B("apex_shortlist", "MathArena Apex Shortlist", "math", ma="apex/shortlist_2025.yaml", fmt="numeric", pub=1,
  aliases=["Apex Shortlist", "APEX shortlist", "Apex-Shortlist", "MathArena Apex Shortlist 2025"],
  notes="Shortlist of hard final-answer problems from which MathArena Apex was drawn; separate from apex_2025.")
B("nl2repo", "NL2Repo-Bench", "agentic", arxiv="2512.12730", fmt="code_exec", pub=1,
  aliases=["NL2Repo", "NL2Repo Bench"],
  notes="Build an installable Python library from a natural-language spec; scored by the upstream pytest suite "
        "(average test pass rate).")
B("ojbench", "OJBench", "code", arxiv="2506.16395", fmt="code_exec", pub=1, n=232, n_src="paper abstract",
  aliases=["OJ-Bench", "OJ Bench"],
  notes="NOI/ICPC problems with official tests. Python and C++ settings exist; merge.bkey drops '(cpp)', so both "
        "land here (check setting).")
B("babyvision", "BabyVision", "multimodal", arxiv="2601.06521", fmt="other", pub=1, n=388, n_src="paper abstract",
  aliases=["Baby Vision"])
B("global_piqa", "Global PIQA", "multilingual", arxiv="2510.24081", fmt="mc2", pub=1, ver="piqa",
  aliases=["Global-PIQA", "GlobalPIQA"])
B("minerva_math", "Minerva Math (OCWCourses)", "math", arxiv="2206.14858", fmt="exact", pub=1,
  aliases=["Minerva Math", "Minerva-Math", "MinervaMath", "OCWCourses", "OCW Courses"],
  notes="Undergraduate STEM problems from MIT OpenCourseWare introduced with Minerva (Lewkowycz et al.).")
B("sciq", "SciQ", "knowledge", arxiv="1707.06209", fmt="mc4", pub=1, aliases=["Sci Q", "SciQA"])
B("popqa", "PopQA", "knowledge", arxiv="2212.10511", fmt="exact", pub=1, aliases=["Pop QA"])
B("pope", "POPE", "multimodal", arxiv="2305.10355", fmt="mc2", pub=1,
  aliases=["Polling-based Object Probing Evaluation"],
  notes="Yes/no object-hallucination probes; sources report accuracy or F1.")
B("screenspot_v2", "ScreenSpot-v2", "multimodal", arxiv="2410.23218", fmt="other", pub=1,
  aliases=["ScreenSpot-V2", "ScreenSpot_v2", "ScreenSpot v2", "ScreenSpotV2"],
  notes="Corrected ScreenSpot GUI-grounding set released with OS-Atlas.")
