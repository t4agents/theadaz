"""User-facing fixed messages. NOT_FOUND_MESSAGE must match the policy agent prompt exactly."""

NOT_FOUND_MESSAGE = "I couldn't find that in the approved knowledge base."
BLOCKED_MESSAGE = "I can't help with that request."
OUT_OF_SCOPE_MESSAGE = (
    "I can help with insurance policy questions and the status of your claims. "
    "Could you rephrase your question along those lines?"
)
UNABLE_MESSAGE = "I wasn't able to complete that request. Please try again or contact support."
