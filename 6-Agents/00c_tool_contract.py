# 00c_tool_contract.py: the JSON contract the model sees for get_weather (Chapter 6, Listing 6.4).
# convert_to_openai_tool builds the same JSON that bind_tools sends with every request.
# No API key or internet needed. Run from the repository root:
#   python "6-Agents/00c_tool_contract.py"

import json

from langchain_core.utils.function_calling import convert_to_openai_tool

from weather_tools import get_weather

contract = convert_to_openai_tool(get_weather)
print(json.dumps(contract, indent=2, ensure_ascii=False))   # keep ° readable
