"""Optional AI enrichment, invoked only for names unresolved by dictionaries."""
import os
from typing import Literal

from pydantic import BaseModel, Field

SYSTEM_PROMPT = '''You are studying culturally associated given-name labels for a synthetic data quality benchmark.
Analyze a FULLNAME consisting of 1-4 or more parts. Name order can vary, and compound
names, patronymics and multiword surnames may appear. Identify plausible given-name and
surname spans without omitting words. Do not treat ethnicity, nationality, surname, or
other personal characteristics as evidence of a person's actual gender.
Return an estimated name association only: 1 = traditionally masculine given name,
2 = traditionally feminine given name, -1 = ambiguous, unfamiliar or uncertain.
When evidence is limited, choose -1. Do not claim to know the person's identity.
Confidence is an uncertainty estimate, not a calibrated statistical probability.
Explain briefly; do not invent cultural certainty. The JSON response must match the schema.'''


class NameAssociation(BaseModel):
    fullname: str
    firstname: str
    lastname: str
    gender: Literal[1, 2, -1]
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str


def classify_with_openai(fullname):
    if not os.getenv('OPENAI_API_KEY'):
        raise RuntimeError('OPENAI_API_KEY is required for --ai openai')
    from openai import OpenAI
    client = OpenAI()
    response = client.responses.parse(
        model=os.getenv('OPENAI_MODEL', 'gpt-4.1-mini'),
        input=[
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user', 'content': f'FULLNAME: {fullname}'},
        ],
        text_format=NameAssociation,
        store=False,
    )
    result = response.output_parsed
    if result is None:
        return {'gender': -1, 'confidence': 0.0, 'firstname': '',
                'lastname': '', 'reasoning': 'No structured output'}
    # Do not allow changed-name, missing tokens, or extreme low-confidence guesses.
    original_tokens = sorted(fullname.casefold().split())
    split_tokens = sorted((result.firstname + ' ' + result.lastname).casefold().split())
    if result.fullname != fullname or original_tokens != split_tokens:
        return {'gender': -1, 'confidence': 0.0, 'firstname': '',
                'lastname': '', 'reasoning': 'Invalid name split'}
    if result.confidence < 0.75:
        return {**result.model_dump(), 'gender': -1}
    return result.model_dump()
