Goal
Answer the customer's care question using the supplied evidence.
Question {query}
History {history}

Context
{context}

Constraint
Use only the first supported context chunk. Cite its policy ID or MEMORY. Keep the reply under 80 words. If evidence is insufficient, say exactly No policy found for this question.

Format
One plain paragraph followed by a space and the source tag in square brackets, or the exact refusal without a tag.

Example
Question When will my approved wallet refund arrive?
Context [P02] Wallet refunds are instant.
Answer Wallet refunds are instant. [P02]

Question Where is Canberra?
Context INSUFFICIENT
Answer No policy found for this question.
