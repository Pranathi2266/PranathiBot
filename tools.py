
import os
import ast
import operator

from langchain_core.tools import tool
from langchain_tavily import TavilySearch

from database import save_memory, search_memories
from rag import search_documents


def make_tools(thread_id: str):

    @tool
    def calculator(expression: str) -> str:
        """Calculate basic mathematical expressions."""

        allowed_operators = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
            ast.Pow: operator.pow,
            ast.USub: operator.neg,
        }

        def evaluate(node):
            if isinstance(node, ast.Constant) and isinstance(
                node.value, (int, float)
            ):
                return node.value

            if isinstance(node, ast.BinOp):
                op_type = type(node.op)

                if op_type not in allowed_operators:
                    raise ValueError("Unsupported operator")

                return allowed_operators[op_type](
                    evaluate(node.left),
                    evaluate(node.right),
                )

            if isinstance(node, ast.UnaryOp):
                op_type = type(node.op)

                if op_type not in allowed_operators:
                    raise ValueError("Unsupported operator")

                return allowed_operators[op_type](evaluate(node.operand))

            raise ValueError("Invalid mathematical expression")

        try:
            tree = ast.parse(expression, mode="eval")
            return str(evaluate(tree.body))
        except Exception as error:
            return f"Calculation error: {error}"

    @tool
    def document_search(question: str) -> str:
        """Search uploaded documents for relevant information."""

        results = search_documents(thread_id, question)

        if not results:
            return "No relevant information found in uploaded documents."

        return "\n\n".join(results)

    @tool
    def remember_information(information: str) -> str:
        """Save useful information in the conversation memory."""

        save_memory(thread_id, information)

        return "Information saved successfully."

    @tool
    def recall_information(query: str) -> str:
        """Retrieve previously saved information from memory."""

        results = search_memories(thread_id, query)

        if not results:
            return "No matching memories found."

        return "\n".join(results)

    tools = [
        calculator,
        document_search,
        remember_information,
        recall_information,
    ]

    if os.getenv("TAVILY_API_KEY"):
        web_search = TavilySearch(max_results=5)
        tools.append(web_search)

    return tools
