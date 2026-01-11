# src/stages/stage2_scoring.py
import json
from typing import Dict, List
from openai import OpenAI
from src.models import Stage2Output, ExpandedQueries
from config.prompts import STAGE_2_SYSTEM_PROMPT

class Stage2Scorer:
    def __init__(self, model_name="gpt-4o"):
        self.client = OpenAI()
        self.model_name = model_name

    def run(self, stage1_data: Dict) -> Dict:
        """
        執行 Stage 2: 讀取 Stage 1 的 20 個詞，進行評分與路由分配。
        """
        print(f"[*] Stage 2 Running: Scoring and Routing queries...")

        # 1. 整理輸入資料 (把 Stage 1 複雜的 JSON 簡化成純文字列表給 LLM 看，節省 Token)
        # 我們假設 stage1_data 是一個 Dictionary (從 model_dump() 出來的)
        raw_queries = [item['query_text'] for item in stage1_data.get('queries', [])]
        
        if not raw_queries:
            print("[!] Error: No queries found in Stage 1 output.")
            return {}

        queries_str = "\n".join(f"- {q}" for q in raw_queries)

        # 2. 呼叫 LLM
        try:
            completion = self.client.beta.chat.completions.parse(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": STAGE_2_SYSTEM_PROMPT},
                    {"role": "user", "content": f"待審核的查詢列表：\n{queries_str}"},
                ],
                response_format=Stage2Output,
                temperature=0.2, # 低溫，要求精準分類，不要創意
            )
            
            # 3. 回傳結果
            result = completion.choices[0].message.parsed.model_dump()
            
            # 簡單統計
            total_selected = sum(len(v) for v in result.values())
            print(f"[+] Stage 2 Completed: Routed {total_selected} queries into 5 Blocks.")
            return result

        except Exception as e:
            print(f"[!] Error in Stage 2: {e}")
            return {}