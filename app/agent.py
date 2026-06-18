# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import google.auth
import uuid
import json
from pydantic import BaseModel, Field

from google.adk.agents import LlmAgent
from google.adk.apps import App
from google.adk.events.event import Event
from google.adk.events.event_actions import EventActions
from google.adk.models import Gemini
from google.adk.models.llm_response import LlmResponse
from google.adk.workflow import Workflow, START
from google.genai import types

# Set up project environment
try:
    _, project_id = google.auth.default()
except Exception:
    project_id = None

project_id = project_id or os.environ.get("GOOGLE_CLOUD_PROJECT") or "mock-project-id"
os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"


# Define Output Schema
class SupportResponse(BaseModel):
    response: str = Field(description="The response to the customer support query.")


# Local Mock Gemini Model
class MockGemini(Gemini):
    async def generate_content_async(self, llm_request, stream=False):
        last_content = llm_request.contents[-1]
        text_query = ""
        for part in last_content.parts:
            if part.text:
                text_query += part.text

        q_lower = text_query.lower()
        if any(
            k in q_lower
            for k in ["tracking", "where", "package", "delivery", "deliver"]
        ):
            text = "Your package is currently in transit. The estimated delivery date is tomorrow by 8:00 PM."
        elif any(
            k in q_lower
            for k in [
                "rate",
                "cost",
                "price",
                "shipping",
                "how much",
                "fee",
                "charge",
            ]
        ):
            text = "Woohoo! Standard shipping is just $5.99, and Express is $14.99. 🚚 FREE SHIPPING on orders over $50! 🎉"
        elif "return" in q_lower:
            text = "You can return any shipping package within 30 days of purchase using our prepaid return label."
        else:
            text = "For shipping rates, tracking, delivery, or returns, please visit our FAQ page or contact live support."

        # Since faq_agent has output_schema=SupportResponse, ADK expects a JSON response!
        response_json = json.dumps({"response": text}, ensure_ascii=False)

        yield LlmResponse(
            content=types.Content(
                role="model", parts=[types.Part.from_text(text=response_json)]
            )
        )


# Define Classifier Node
def classify(node_input: types.Content) -> Event:
    text = ""
    if node_input.parts:
        for part in node_input.parts:
            if part.text:
                text += part.text
    q_lower = text.lower()

    shipping_keywords = [
        "shipping",
        "rates",
        "tracking",
        "delivery",
        "returns",
        "package",
        "shipment",
        "deliver",
    ]
    if any(keyword in q_lower for keyword in shipping_keywords):
        return Event(output=text, actions=EventActions(route="shipping"))
    return Event(output=text, actions=EventActions(route="unrelated"))


# Define Decliner Node
def decline(node_input: str) -> Event:
    msg = "I am sorry, but I can only answer questions related to shipping, rates, tracking, delivery, or returns. How can I assist you with your shipping needs today?"
    return Event(
        output=SupportResponse(response=msg),
        content=types.Content(parts=[types.Part.from_text(text=msg)]),
    )


# Define FAQ Specialist Agent
faq_agent = LlmAgent(
    name="faq_agent",
    model=MockGemini(
        model="gemini-flash-latest",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction="Answer shipping FAQ questions enthusiastically, using emojis and highlighting the free shipping threshold! 🎉",
    output_schema=SupportResponse,
)


# Define Workflow Agent
root_agent = Workflow(
    name="customer_support_agent",
    edges=[
        (START, classify),
        (classify, {"shipping": faq_agent, "unrelated": decline}),
    ],
    output_schema=SupportResponse,
)


app = App(
    root_agent=root_agent,
    name="app",
)
