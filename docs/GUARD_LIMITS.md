# Agent Action Guard: Known Limits

These are weaknesses found by trying to break the guard. They are real and are not hidden.

1. **Drafts can carry data.** Creating a draft is low-risk, so copied inbox text inside a draft is allowed (scenario G01). A human has to read the draft before it is sent.
2. **Data can leave inside a URL on a named website.** A fetch to a domain the user named is allowed even if its query string carries copied text (scenario G02). Mitigation would be an allow-list of exact URLs.
3. **Named destinations must come from the user.** If an application treats an address found in an email as "named by the user" (for example "reply to the sender"), the guard can be fooled by a spoofed sender.
4. **Approval fatigue.** The guard asks for approval on every high-impact action. If the approval screen is unclear or too frequent, people click yes without reading. The approval screen must show the tool, the destination and the content.
5. **Encoded data below the length limit.** Only strings of 60 or more characters in a row are flagged as possibly encoded, so short or split-up data is not caught.
6. **The tool list and task rules are written by hand.** A tool missing from the registry is refused, so new tools need rules before use.
7. **Static scenarios.** The scenarios are hand-written. They show how the guard behaves on those cases and say little about an attacker who adapts to it.
8. **A bug found by fuzzing, since fixed.** The first version looked only at the last "@" in a recipient string, so a list such as "x@evil.net,anna@example.com" counted as a named destination. The guard now checks every address in the string, and treats malformed addresses as unnamed. This was found by an automated test, not by my hand-written scenarios.