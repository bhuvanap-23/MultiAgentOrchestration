from agents.linkedin_writer import compose

BLOG = "# Testing a payment API\n\nRun a test for a declined card. Check that the test verifies the response and the account balance. A passing test alone cannot tell you which cases you forgot."
STYLE = "Write a technical blog with headings, a worked example, limitations and conclusion."


def blog_writer(api, data):
    return compose(api, data, "blog", STYLE, BLOG)
