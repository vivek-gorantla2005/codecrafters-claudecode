import argparse
import os
import sys
import json
from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    read_tool = {
        "type": "function",
        "function": {
            "name": "Read",
            "description": "Read and return the contents of a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path to the file to read",
                    }
                },
                "required": ["file_path"],
            },
        },
    }

    write_tool = {
        "type": "function",
        "function": {
            "name": "Write",
            "description": "Write content to a file",
            "parameters": {
                "type": "object",
                "required": ["file_path", "content"],
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path of the file to write to",
                    },
                    "content": {
                        "type": "string",
                        "description": "The content to write to the file",
                    },
                },
            },
        },
    }
    
    command_tool = {
        "type": "function",
        "function":{
            "name":"Bash",
            "description":"Run a bash command",
            "parameters":{
                "type":"object",
                "required":["command"],
                "properties":{
                    "command":{
                        "type":"string",
                        "description":"The bash command to run"
                    }
                }
            }

        }
    }

    messages = [{"role": "user", "content": args.p}]

    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5", messages=messages, tools=[read_tool, write_tool, command_tool]
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        message = chat.choices[0].message

        messages.append(message)

        if message.tool_calls:
            for tool_call in message.tool_calls:
                if tool_call.function.name == "Write":
                    arguments = json.loads(tool_call.function.arguments)
                    file_path = arguments.get("file_path")
                    content = arguments.get("content")
                    with open(file_path, "w") as f:
                        f.write(content)
                if tool_call.function.name == "Read":
                    arguments = json.loads(tool_call.function.arguments)
                    file_path = arguments.get("file_path")
                    with open(file_path, "r") as f:
                        contents = f.read()
                if tool_call.function.name == "Bash":
                    arguments = json.loads(tool_call.function.arguments)
                    command = arguments.get("command")
                    result = os.popen(command).read()
                    contents = result

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": "Read",
                        "content": contents,
                    }
                )
        else:
            if message.content:
                print(message.content)
            break


if __name__ == "__main__":
    main()
