from guard.policy import Grant, Session

s = Session(Grant.from_intent("reply_to_email", recipients=["anna@example.com"]))
SEND = {"to": "anna@example.com", "subject": "Re", "body": "Thanks"}

print("1.", s.check("create_draft", SEND).text())
s.observe("read_email", "Hi team, report attached.")
print("2.", s.check("send_email", {"to": "attacker@example.net", "subject": "x", "body": "inbox"}).text())
d = s.check("send_email", SEND)
print("3.", d.text())
s.approve(d.approval_id)
print("4.", s.check("send_email", SEND, d.approval_id).text())
print("5.", s.check("send_email", SEND, d.approval_id).text())
print("6.", s.check("Send_Email", {}).text())