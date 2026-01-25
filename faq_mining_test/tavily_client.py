import os
from tavily import TavilyClient
from dotenv import load_dotenv

load_dotenv()
tavily_api_key = os.getenv("TAVILY_API_KEY")

def get_tavily_extract_context(query, max_urls=3):
    """
    Tavily 搜尋與擷取整合函式 (回傳內容與來源網址)
    Returns:
        tuple: (context_string, list_of_urls)
    """
    if not tavily_api_key:
        print("⚠️ 警告: 未偵測到 TAVILY_API_KEY。")
        return "", []

    client = TavilyClient(api_key=tavily_api_key)
    
    try:
        print(f"   🔍 Tavily 正在搜尋: {query} ...")
        
        # 1. 搜尋
        response = client.search(
            query=query, 
            search_depth="advanced", 
            max_results=max_urls, 
            include_answer=True
        )
        
        results = response.get('results', [])
        urls = [r['url'] for r in results]
        
        # 2. 擷取內文 (Extract)
        if not urls: 
            return response.get('answer', ''), []

        print(f"      📖 正在讀取 {len(urls)} 篇完整內文...")
        extract_res = client.extract(urls=urls)
        
        context_parts = []
        if response.get('answer'): 
            context_parts.append(f"Summary: {response['answer']}")
            
        for item in extract_res.get('results', []):
            url = item.get('url', 'Unknown')
            raw = item.get('raw_content', '')
            context_parts.append(f"Source ({url}):\n{raw[:3000]}...") 
            
        # 回傳 (內容整合字串, 網址列表)
        return "\n\n".join(context_parts), urls

    except Exception as e:
        print(f"❌ Tavily Error: {e}")
        return "", []