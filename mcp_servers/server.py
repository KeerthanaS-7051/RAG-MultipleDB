from fastapi import FastAPI
from fastmcp import FastMCP
from mcp_servers.sql_tool import SQLTool
from mcp_servers.rag_tool import RAGTool
from mcp_servers.memory_store import memory_store

class ChinookChatbotServer(FastMCP):
    def __init__(self):
        super().__init__(name="ChinookChatbotServer")
        self.app = FastAPI()

        self.session_memories = {}  
        self.sql_tool = SQLTool(db_path="chinook.sqlite")
        self.rag_tool = RAGTool(sql_tool=self.sql_tool, session_memories=self.session_memories)
        self.add_tool(self.sql_tool)
        self.add_tool(self.rag_tool)

        @self.app.post("/call_tool")
        async def call_tool(request: dict):
            tool_name = request.get("tool")
            args = request.get("args", {})
            session_id = args.get("session_id", "default")  
            print(f"Received tool call: {tool_name}, session={session_id}, args={args}")

            if session_id not in self.session_memories:
                self.session_memories[session_id] = []

            tool = await self.get_tool(tool_name)
            if not tool:
                return {"output": f"Tool '{tool_name}' not found"}

            result = await tool.run(**args)

            if isinstance(result, dict) and "answer" in result:
                question = args.get("question", "")
                answer = result.get("answer", "")
                tables_used = result.get("tables_used", [])
                memory_store.save_turn(session_id, question, answer, tables_used)
                self.session_memories[session_id].append({"role": "assistant", "content": answer})

            return {"output": result}
