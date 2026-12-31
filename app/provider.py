
import os
import httpx
import json

from langchain_groq import ChatGroq

from app.contracts import PrivacyBlockedError
from app.contracts import Message, Messages

class GroqProvider:
    def __init__(self, validator, transport = None):

        self.validator = validator
        self.model_name = os.environ["GROQ_MODEL"]

        self.http_client = httpx.Client(
            transport=transport,
            timeout=20.0,
            follow_redirects=False,
            event_hooks={"request": [self.validate_request]} 
        )

        self.model = ChatGroq(
            model=self.model_name,
            api_key=os.environ["GROQ_API_KEY"],
            base_url="https://api.groq.com",
            temperature=0,
            max_tokens=1024,
            timeout=20,
            max_retries=0,
            streaming=False,
            http_client=self.http_client,
        )

    def validate_request(self, request):
        try:
            if str(request.url) != ("https://api.groq.com/openai/v1/chat/completions"):
                raise ValueError("inappropriate destination")

            body = json.loads(request.content)

            # allowed fields for later

            if body.get("model") != self.model_name:
                raise ValueError("unexpected model")

            raw_messages = body["messages"]

            if not raw_messages:
                raise ValueError("empty serialized messages")

            messages = []

            for item in raw_messages:
                if not isinstance(item, dict):
                    raise TypeError("invalid serialized message")

                if set(item) != {"role", "content"}:
                    raise ValueError("unexpected message fields")

                if item["role"] not in ("system", "user"):
                    raise ValueError("invalid message role")

                if not isinstance(item["content"], str):
                    raise TypeError("invalid message content")

                messages.append(
                    Message(
                        role=item["role"],
                        content=item["content"],
                    )
                )

            if self.validator.validate(tuple(messages)) is not True:
                raise ValueError("serialized payload rejected")

            if not isinstance(raw_messages, list):
                raise TypeError("invalid serialized messages")

        except Exception:
            raise PrivacyBlockedError("serialized payload validation failed") from None


    def invoke(self, messages: Messages) -> str:
        payload = [("human" if message.role == "user" else "system", message.content) for message in messages]

        response = self.model.invoke(payload)
        return response.content

    def close(self):
        self.model = None
        self.http_client.close()

