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

from google.adk.events.event import Event
from google.genai import types

from app.agent import SupportResponse, classify, decline


def test_classify_shipping_query() -> None:
    # Test query containing shipping keywords
    content = types.Content(
        role="user", parts=[types.Part.from_text(text="Where is my package?")]
    )
    event = classify(content)
    assert event.actions.route == "shipping"


def test_classify_unrelated_query() -> None:
    # Test unrelated query
    content = types.Content(
        role="user", parts=[types.Part.from_text(text="What is the capital of France?")]
    )
    event = classify(content)
    assert event.actions.route == "unrelated"


def test_decline_node() -> None:
    # Test decline node output and content
    event = decline("What is the capital of France?")
    assert isinstance(event, Event)
    assert isinstance(event.output, SupportResponse)
    assert "shipping, rates, tracking, delivery, or returns" in event.output.response
    assert (
        "shipping, rates, tracking, delivery, or returns" in event.message.parts[0].text
    )
