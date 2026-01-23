import os
from serpapi import GoogleSearch
import json

def filter_brand_safety(queries, allowed_brands_str):
    """
    清洗器：移除任何包含常見競品品牌的關鍵字。
    """
    # 🔴 在這裡定義你想封殺的競品 (黑名單)
    known_competitors = [
        "Eppendorf", "Gilson", "Thermo", "Mettler", "Sartorius", 
        "Rainin", "Brand", "Hamilton"
    ]
    
    safe_queries = []
    # 轉成小寫方便比對
    allowed_list = [b.strip().lower() for b in allowed_brands_str.split(",")]
    
    print("🧹 正在執行品牌安全清洗...")
    
    for item in queries:
        # 處理資料格式差異 (有些是字串，有些是 dict)
        q_text = item if isinstance(item, str) else item.get('query', '')
        q_lower = q_text.lower()
        
        # 檢查是否包含黑名單中的競品
        has_competitor = any(comp.lower() in q_lower for comp in known_competitors)
        
        # 邏輯：有競品就殺 (除非該競品也在你的白名單內，但這邏輯通常互斥)
        if has_competitor:
            # 再次確認它不是我們自己的品牌 (防止误判)
            is_my_brand = any(my_brand in q_lower for my_brand in allowed_list)
            if not is_my_brand:
                print(f"   🚫 移除競品詞: {q_text}")
                continue
            
        safe_queries.append(item)
        
    return safe_queries

def fetch_serp_signals(queries_to_check):
    """
    使用 SerpApi 抓取真實的 PAA 和 Related Searches。
    """
    api_key = os.getenv("SERPAPI_KEY")
    if not api_key: 
        print("⚠️ 警告: 未設定 SERPAPI_KEY，跳過真實驗證。")
        return []

    harvested_queries = []
    seen_queries = set()

    print(f"🕵️ 正在執行 SERP 驗證，共 {len(queries_to_check)} 個種子查詢...")

    for query in queries_to_check:
        params = {
            "q": query,
            "location": "Taiwan",
            "hl": "zh-TW",
            "gl": "tw",
            "google_domain": "google.com.tw",
            "api_key": api_key
        }

        try:
            search = GoogleSearch(params)
            results = search.get_dict()

            # 1. PAA (People Also Ask)
            if "related_questions" in results:
                for item in results["related_questions"]:
                    question = item.get("question")
                    if question and question not in seen_queries:
                        harvested_queries.append({
                            "query": question, "type": "PAA", "signal": "Green", "source_seed": query
                        })
                        seen_queries.add(question)

            # 2. Related Searches
            if "related_searches" in results:
                for item in results["related_searches"]:
                    related_q = item.get("query")
                    if related_q and related_q not in seen_queries:
                        harvested_queries.append({
                            "query": related_q, "type": "Related", "signal": "Green", "source_seed": query
                        })
                        seen_queries.add(related_q)

        except Exception as e:
            print(f"❌ 查詢 '{query}' 失敗: {e}")

    return harvested_queries

def merge_and_tag(ai_queries, serp_queries, allowed_brands_str):
    """
    合併 AI 與 SERP 結果，並執行最終的品牌清洗。
    """
    # 1. 清洗 SERP 抓回來的 (可能有競品)
    clean_serp = filter_brand_safety(serp_queries, allowed_brands_str)
    
    # 2. 清洗 AI 產出的 (可能有競品)
    clean_ai = filter_brand_safety(ai_queries, allowed_brands_str)
    
    final_pool = []
    final_pool.extend(clean_serp)
    
    # 建立查找表以避免重複
    serp_texts = {item['query'] for item in clean_serp}
    
    for q in clean_ai:
        q_text = q if isinstance(q, str) else q['query']
        if q_text not in serp_texts:
            final_pool.append({
                "query": q_text,
                "type": "AI_Generated",
                "signal": "Yellow", # 黃燈：需確認
                "source_seed": "GPT-4"
            })
            
    return final_pool