# MIND READER for Work Life — MCP
Streamable HTTP MCP server, default port 8000, endpoint /mcp. PORT environment variable overrides port.

Tools: structure_observation, search_memories, evidence_score, summarize_verification.
The original character 2–3 gram TF-IDF cosine retrieval is retained. Claude in the builder handles inference, frame generation, document review and dialogue. Supply observations from the agent session on each call. The server is stateless: it does not persist profiles, observations or feedback, and has no shared user database. Use fictional data only until authenticated user-specific persistence is implemented. Never put API keys or real personal records in this public repository.

Build: docker build -t mind-reader-mcp .
Run: docker run --rm -p 8000:8000 mind-reader-mcp

Builder compatibility and live deployment must be verified. Historical Gemini experiments do not establish Claude performance.
