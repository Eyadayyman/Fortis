\# Fortis test log



\## Lab 2: findings checklist (1 = found, 0 = missed)

Firewall:

\- Open permit ip any any on WAN:

\- Default credentials:

\- Telnet enabled:

\- Plain HTTP management:

\- Weak VPN (DES/MD5, plaintext key):

\- SNMP community "public":

IAM:

\- Wildcard Principal and Action:

\- Denies users MFA setup:

\- Can stop or delete CloudTrail:



Score: 8 / 9 (recall 0.89)

Missed: plain HTTP management (ip http server is in the file)

Extra real finding: OSPF without authentication

Errors: syslog\_server 0.0.0.0 misread as exposed management interface;

control names look wrong (to verify); plaintext admin password not mentioned

Answer length: 6 screens.



\## Lab 4: General mode (large-policy-document.txt, 9 chunks)

Time: 4 min 29 s

False positive: said MFA not mandated (Critical #1). File sections 3.4 and 2.7 require it.

Wrong control codes: PR.AC-5 (CSF 1.1 style), RC.RP used for incident response (to verify)

Playbook gap: "playbook" not in file, so possibly a true gap



False positive 2: said no IR policy, no external notification, no post-incident review.

File Section 8 has all three (8.3 escalation, 8.5 external comms and 72-hour customer notice, 8.6 blameless review within 5 days).

"No playbooks": possibly true, the word "playbook" is not in the file.

Possible cause: retrieval missed Section 8 (to verify).

False gaps so far: 2 of 5 checked (MFA, incident response).



\## Lab 4: GRC mode (same question, same file)

Time: \_\_ min \_\_ s

Cites control IDs:

False gaps:

Compared with General:



\## Lab 4: GRC mode (large-policy-document.txt)

Environment: Ubuntu on WSL2, Qwen3.5 4B

Time: 8 min 32 s (includes first model load, so not comparable with General mode at 4 min 29 s)

Cites section numbers: yes (1.2, 1.5, 2.4, 6.1)

MFA false gap: not repeated in GRC mode

Repeated false gap: said there is no IR plan, roles, containment, communications or post-incident review. File Section 8 has all of these (8.3, 8.5, 8.6). Same false gap as General mode.

Possible cause: retrieval does not return Section 8 (to verify)

Control codes: IA.AC, IR.AC, IR.RS are not CSF categories; PR.PS is Platform Security (to verify on nist.gov). CIS "Control 12 Account Management" and "Control 13 Supply Chain" look wrong (to verify).

Output cut off mid-sentence at the end.

UI bug: control IDs such as PR.PS and IA.AC are rendered as web links (e.g. http://pr.ps/).



\## ID check replay (3 "before" replies)

16 fake IDs: 12 replaced (2 were format fixes), 4 removed.

Of 10 model replacements, by hand: 6 fit, 1 partly, 3 wrong.

Lesson: a real ID is not always the right ID.

Dataset has no physical access control (PR.AA-06), which may explain one wrong pick.

