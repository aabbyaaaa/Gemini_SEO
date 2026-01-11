# src/stages/stage1_expansion.py
import json
from typing import List, Dict
from openai import OpenAI
from src.models import ExpandedQueries
from config.prompts import STAGE_1_SYSTEM_PROMPT

class Stage1QueryExpander:
    def __init__(self, model_name="gpt-4o"):
        self.client = OpenAI() # 會自動讀取 .env 中的 Key
        self.model_name = model_name

    def run(self, seeds: List[str]) -> Dict:
        """執行 Stage 1: 關鍵字擴充"""
        print(f"[*] Stage 1 Running: Expanding seeds {seeds}...")
        
        keywords_str = ", ".join(seeds)
        # 填入 Prompt 變數
        formatted_prompt = STAGE_1_SYSTEM_PROMPT.format(keywords_str=keywords_str)

        try:
            completion = self.client.beta.chat.completions.parse(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": formatted_prompt},
                    {"role": "user", "content": "Start expansion based on the seeds."},
                ],
                response_format=ExpandedQueries,
                temperature=0.7,
            )
            
            # 轉成 Dictionary 回傳，方便後續處理
            result = completion.choices[0].message.parsed.model_dump()
            print(f"[+] Stage 1 Completed: Generated {len(result['queries'])} queries.")
            return result

        except Exception as e:
            print(f"[!] Error in Stage 1: {e}")
            return {"queries": []}