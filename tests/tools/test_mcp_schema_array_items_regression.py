from tools.mcp_tool import _normalize_mcp_input_schema


def test_array_without_items_gets_placeholder_schema():
    """OpenAI Codex rejects array schemas that omit the items field."""
    schema = _normalize_mcp_input_schema(
        {
            "type": "object",
            "properties": {
                "dataSourceParams": {
                    "type": "array",
                },
            },
        }
    )

    assert schema["properties"]["dataSourceParams"]["items"] == {}
