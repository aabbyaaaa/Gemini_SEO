import os
from serpapi import GoogleSearch
import json

# 確保你有載入 .env
# from dotenv import load_dotenv
# load_dotenv()

def fetch_serp_signals(queries_to_check):
    """
    使用 SerpApi 抓取真實的 PAA 和 Related Searches。
    
    Args:
        queries_to_check (list): 一個包含 3-5 個核心查詢詞的字串列表。
                                 建議包含：主關鍵字 + 1個新手詞 + 1個專家詞。
    
    Returns:
        list: 一個包含所有「已驗證真實問題」的列表 (含來源標記)。
    """
    
    api_key = os.getenv("SERPAPI_KEY")
    if not api_key:
        raise ValueError("缺少 SERPAPI_KEY，請檢查 .env 設定。")

    harvested_queries = []
    seen_queries = set() # 用來去重

    print(f"🕵️ 正在執行 SERP 驗證，共 {len(queries_to_check)} 個種子查詢...")

    for query in queries_to_check:
        params = {
            "q": query,
            "location": "Taiwan", # 或你的目標地區
            "hl": "zh-TW",        # 語言
            "gl": "tw",           # 國家
            "google_domain": "google.com.tw",
            "api_key": api_key
        }

        try:
            search = GoogleSearch(params)
            results = search.get_dict()

            # 1. 抓取 People Also Ask (PAA) - 這是 Block 5 FAQ 的金礦
            if "related_questions" in results:
                for item in results["related_questions"]:
                    question = item.get("question")
                    if question and question not in seen_queries:
                        harvested_queries.append({
                            "query": question,
                            "type": "PAA",     # 標記來源
                            "signal": "Green", # 綠燈：保證有人搜
                            "source_seed": query
                        })
                        seen_queries.add(question)

            # 2. 抓取 Related Searches (相關搜尋) - 這是 Block 1-4 的流量保證
            if "related_searches" in results:
                for item in results["related_searches"]:
                    related_q = item.get("query")
                    if related_q and related_q not in seen_queries:
                        harvested_queries.append({
                            "query": related_q,
                            "type": "Related", # 標記來源
                            "signal": "Green", # 綠燈
                            "source_seed": query
                        })
                        seen_queries.add(related_q)

        except Exception as e:
            print(f"❌ 查詢 '{query}' 失敗: {e}")

    print(f"✅ 驗證完成！共捕獲 {len(harvested_queries)} 個真實信號查詢。")
    return harvested_queries

def merge_and_tag(ai_queries, serp_queries):
    """
    將 AI 生成的詞 (Stage 1) 與 SERP 抓到的真實詞 (Validator) 合併。
    """
    final_pool = []
    
    # 1. 先加入 SERP 驗證過的詞 (優先級最高，標記為綠燈)
    final_pool.extend(serp_queries)
    
    # 2. 建立 SERP 詞的快速查找表 (用於比對)
    serp_query_texts = {item['query'] for item in serp_queries}
    
    # 3. 加入 AI 的詞，並標記燈號
    for q in ai_queries:
        if q in serp_query_texts:
            # 如果 AI 猜的詞剛好也是 SERP 有的，跳過 (因為已經在上面加過了)
            continue
        else:
            # 這是 AI 獨有的詞 (可能是藍海，也可能是垃圾)
            # 標記為黃燈，交給 Stage 2 的 LLM 去判斷是否要用來建立權威性
            final_pool.append({
                "query": q,
                "type": "AI_Generated",
                "signal": "Yellow", # 黃燈：需人工/LLM 判斷
                "source_seed": "GPT-4"
            })
            
    return final_pool

# --- 測試用 ---
if __name__ == "__main__":
    # 假設這是 Stage 1 產出的一小部分
    stage_1_seeds = ["微量吸管", "微量吸管 構造", "微量吸管 校正"] 
    
    # 1. 執行採集
    real_signals = fetch_serp_signals(stage_1_seeds)
    
    # 2. 假設這是 Stage 1 完整的 AI 列表
    ai_generated_list = ["微量吸管原理", "微量吸管怎麼用", "微量吸管 構造", "Future of pipetting"]
    
    # 3. 合併
    mixed_pool = merge_and_tag(ai_generated_list, real_signals)
    
    print("\n--- 送入 Stage 2 的最終池 (前 5 筆) ---")
    print(json.dumps(mixed_pool[:5], indent=2, ensure_ascii=False))