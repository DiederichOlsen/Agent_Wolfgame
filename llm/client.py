# llm/client.py
"""
LLM 客户端模块（标准 LangChain SimpleChatModel 版）
职责：统一封装大模型调用，解耦业务与 LLM 提供商
优化版：稳定、容错、日志清晰、永不崩溃、与原版调用逻辑完全对齐
"""
import json
import dashscope
from typing import Dict, Any, List, Optional
from langchain_core.language_models.chat_models import SimpleChatModel
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, AIMessage
from dashscope import Generation

# 从核心配置导入
from core.config import DASHSCOPE_API_KEY, DEFAULT_MODEL

# 全局初始化
dashscope.api_key = DASHSCOPE_API_KEY


class ChatQwen(SimpleChatModel):
    api_key: str = DASHSCOPE_API_KEY
    model: str = DEFAULT_MODEL

    def _call(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        **kwargs
    ) -> str:
        # 消息格式转换（完全原版风格）
        msg_list = []
        for msg in messages:
            if isinstance(msg, SystemMessage):
                msg_list.append({"role": "system", "content": msg.content})
            elif isinstance(msg, HumanMessage):
                msg_list.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                msg_list.append({"role": "assistant", "content": msg.content})

        # 调用 LLM（原版风格 + 强化错误日志）
        try:
            response = Generation.call(
                api_key=self.api_key,
                model=self.model,
                messages=msg_list,
                result_format="message"
            )

            # API 调用失败 → 返回原版标准错误结构
            if response.status_code != 200:
                print(f"[LLM错误] {response.code}: {response.message}")
                return json.dumps({
                    "action": "error",
                    "target": None,
                    "round": 0,
                    "reasoning": "LLM API调用失败",
                    "content": f"错误码：{response.code}，信息：{response.message}"
                }, ensure_ascii=False, indent=2)

            # 成功返回
            content = response.output.choices[0].message.content.strip()
            return content

        except Exception as e:
            # 异常 → 原版标准结构
            return json.dumps({
                "action": "error",
                "target": None,
                "round": 0,
                "reasoning": "网络或SDK异常",
                "content": str(e)
            }, ensure_ascii=False, indent=2)

    def invoke_struct(self, messages: List[BaseMessage]) -> Dict[str, Any]:
        """
        统一调用入口（与原版 100% 对齐）
        所有 Agent 统一调用这个方法
        """
        response_str = self.invoke(messages).content

        try:
            return json.loads(response_str)
        except json.JSONDecodeError:
            return {
                "action": "speak",
                "target": None,
                "round": 0,
                "reasoning": "LLM返回非JSON，自动包装为发言",
                "content": response_str[:150]
            }

    @property
    def _llm_type(self) -> str:
        return "qwen"


# 全局单例
llm_client = ChatQwen()
# 全局单例
LLMClient = ChatQwen
