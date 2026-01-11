import dspy
import os
import json
from dotenv import load_dotenv

# 匯入我們定義的模組
from signatures import GenerateQueries, DispatchQueries
import validator

# 1. 環境設定
# ---------------------------------------------------------
load_dotenv()  # 讀取 .env 檔案

openai_api_key = os.getenv("OPENAI_API_KEY")
serpapi_key = os.getenv("SERPAPI_KEY")

if not openai_api_key or not serpapi_key:
    raise ValueError("❌ 錯誤：請檢查 .env 檔案，確保 OPENAI_API_KEY 和 SERPAPI_KEY 都有設定。")

# 設定 DSPy 使用 GPT-4o (建議使用較強模型以處理複雜邏輯)
lm = dspy.LM('openai/gpt-4o', api_key=openai_api_key)
dspy.configure(lm=lm)

# 2. 定義主流程
# ---------------------------------------------------------
def run_seo_pipeline(topic):
    print(f"\n🚀 [Start] 正在啟動 SEO 內容架構生成流程：{topic}")
    
    # --- Step 1: Stage 1 多視角生成 ---
    print("\n🔹 [Stage 1] 正在生成 3x15 多視角查詢詞 (AI Reasoning)...")
    generate_prog = dspy.ChainOfThought(GenerateQueries)
    stage1_res = generate_prog(topic=topic)
    
    # 將三個視角的結果合併成一個 AI 原始列表
    ai_queries = []
    # 簡單的解析字串為列表 (DSPy 有時會回傳字串表示的 list，需做安全處理)
    try:
        # 嘗試直接讀取 (如果 DSPy 已經回傳 list)
        q1 = stage1_res.beginner_queries if isinstance(stage1_res.beginner_queries, list) else eval(stage1_res.beginner_queries)
        q2 = stage1_res.expert_queries if isinstance(stage1_res.expert_queries, list) else eval(stage1_res.expert_queries)
        q3 = stage1_res.longtail_queries if isinstance(stage1_res.longtail_queries, list) else eval(stage1_res.longtail_queries)
        
        ai_queries.extend(q1)
        ai_queries.extend(q2)
        ai_queries.extend(q3)
        print(f"   👉 AI 共生成了 {len(ai_queries)} 個候選詞。")
    except Exception as e:
        print(f"   ⚠️ 解析 Stage 1 輸出時發生警告 (可能格式不完美): {e}")
        # 備用方案：如果格式真的爛掉，至少把 raw text 存下來
        ai_queries = str(stage1_res).split(",") 

    # --- Step 2: 驗證層 (Validator) ---
    print("\n🔹 [Validator] 正在執行 SERP 驗證 (尋找 PAA 與真實流量)...")
    
    # 挑選種子詞 (主詞 + 新手第1個 + 專家第1個)
    seeds = [topic]
    if len(ai_queries) > 0: seeds.append(ai_queries[0])
    if len(ai_queries) > 15: seeds.append(ai_queries[15])
    
    # 呼叫 validator.py
    real_signals = validator.fetch_serp_signals(seeds)
    print(f"   👉 從 Google 捕獲了 {len(real_signals)} 個真實信號 (PAA/Related)。")

    # --- Step 3: 合併與標記 (Merge & Tag) ---
    print("\n🔹 [Merge] 正在合併 AI 創意與真實數據...")
    mixed_pool = validator.merge_and_tag(ai_queries, real_signals)
    
    # 顯示一下統計
    green_count = sum(1 for q in mixed_pool if q['signal'] == 'Green')
    yellow_count = sum(1 for q in mixed_pool if q['signal'] == 'Yellow')
    print(f"   👉 最終池：🟢 綠燈 (流量保證): {green_count} 個 | 🟡 黃燈 (潛在權威): {yellow_count} 個")

    # --- Step 4: Stage 2 智能分發 (Dispatcher) ---
    print("\n🔹 [Stage 2] 正在執行智能分發 (Mapping to Blocks 0-5)...")
    dispatch_prog = dspy.ChainOfThought(DispatchQueries)
    
    # 將複雜物件轉為 JSON 字串餵給 LLM，讓它好讀
    input_str = json.dumps(mixed_pool, ensure_ascii=False)
    
    stage2_res = dispatch_prog(queries_with_metadata=input_str)
    
    # --- Step 5: 輸出結果 ---
    print("\n✅ [Finish] 架構生成完成！結果如下：")
    print("="*60)
    
    try:
        # 嘗試解析回傳的 JSON 字串
        final_allocation = json.loads(stage2_res.allocation_json) if isinstance(stage2_res.allocation_json, str) else stage2_res.allocation_json
        print(json.dumps(final_allocation, indent=2, ensure_ascii=False))
        
        # 儲存到檔案 (方便後續寫作步驟使用)
        with open("seo_structure.json", "w", encoding="utf-8") as f:
            json.dump(final_allocation, f, indent=2, ensure_ascii=False)
        print("\n💾 已將結構儲存為 'seo_structure.json'")
        
    except Exception as e:
        print("⚠️ 無法解析為 JSON，顯示原始輸出：")
        print(stage2_res.allocation_json)

# 3. 執行程式
# ---------------------------------------------------------
if __name__ == "__main__":
    # 測試主題
    target_topic = "微量吸管 (Micropipette) 選購與維護"
    run_seo_pipeline(target_topic)