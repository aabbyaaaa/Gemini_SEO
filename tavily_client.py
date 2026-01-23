import os
from tavily import TavilyClient
from dotenv import load_dotenv

# 載入環境變數
load_dotenv()
tavily_api_key = os.getenv("TAVILY_API_KEY")

def get_tavily_extract_context(query, max_urls=3):
    """
    V5.3 升級版：顯示詳細來源 (Title & URL)。
    """
    if not tavily_api_key:
        print("⚠️ 警告: 未偵測到 TAVILY_API_KEY，跳過檢索。")
        return "No external context available."

    client = TavilyClient(api_key=tavily_api_key)
    
    try:
        print(f"   🔍 Tavily 正在搜尋: {query} ...")
        
        # 1. 先搜尋，找出相關網址
        search_response = client.search(
            query=query, 
            search_depth="advanced", 
            max_results=max_urls, 
            include_answer=True
        )
        
        results = search_response.get('results', [])
        urls_to_extract = [r['url'] for r in results]
        direct_answer = search_response.get('answer', '')
        
        # 🟢 [新增] 這裡會直接印出抓到的文章清單
        print(f"\n   ============== 🕵️‍♂️ Tavily 來源清單 ==============")
        if direct_answer:
            print(f"   🤖 AI 摘要答案: {direct_answer[:50]}...")
        
        for i, res in enumerate(results):
            print(f"   📄 [來源 {i+1}] {res['title']}")
            print(f"      🔗 {res['url']}")
        print(f"   =================================================\n")

        if not urls_to_extract:
            return f"Direct Answer: {direct_answer}"

        # 2. 深度抓取內文 (Extract)
        print(f"   📖 正在讀取上述 {len(urls_to_extract)} 篇文章的完整內文...")
        extract_response = client.extract(urls=urls_to_extract)
        
        context_parts = []
        
        # 整合資料
        if direct_answer:
            context_parts.append(f"【Tavily 智能摘要】: {direct_answer}")
            
        for i, item in enumerate(extract_response.get('results', [])):
            url = item.get('url', 'Unknown Source')
            raw_content = item.get('raw_content', '')
            
            # 對應回原本的標題 (簡單比對)
            title = "Unknown Title"
            for res in results:
                if res['url'] == url:
                    title = res['title']
                    break

            if len(raw_content) < 50: continue
            
            # 截斷過長內容，保留精華
            clean_content = raw_content[:4000] 
            
            context_parts.append(f"【參考文獻 {i+1}】\n標題: {title}\n網址: {url}\n內文片段: {clean_content}\n")
            
        return "\n\n".join(context_parts)

    except Exception as e:
        print(f"❌ Tavily Extract Error: {e}")
        return "Extraction failed. Use internal knowledge."