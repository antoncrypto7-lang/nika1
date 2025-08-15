import os
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def chat(model:str, system_prompt:str, messages:list[dict], max_tokens:int=400):
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role":"system","content":system_prompt}] + messages,
        temperature=0.7,
        max_tokens=max_tokens,
        top_p=1,
        frequency_penalty=0.2,
        presence_penalty=0.2,
    )
    return resp.choices[0].message.content.strip()
