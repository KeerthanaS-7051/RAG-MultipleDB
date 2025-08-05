import uvicorn
from mcp_servers.server import ChinookChatbotServer

def main():
    server = ChinookChatbotServer()
    print("🎵 Chinook Chatbot MCP Server running on http://127.0.0.1:8000 ...")
    uvicorn.run(server.app, host="127.0.0.1", port=8000)

if __name__ == "__main__":
    main()
