# Week 2 checkpoint - AI-024 / PS-077

## Local implementation evidence

The engine runs from a chronological command file with Python 3.10+ and no third-party package. The synthetic Week 2 scenario in `examples/week2_commands.jsonl` runs **42 commands** and writes `examples/week2_results.json`. It is a team-created demonstration, not the official sample promised in the assignment email. The official sample files and visible expected outputs have not been received in the team's Gmail assignment thread as checked during this work.

| Core flow | Demonstration and observed result |
| --- | --- |
| Vehicle registration and charges | Five vehicles across private, 2W and LMV transport classes. Rs 5 lakh private car road tax is Rs 65,000; Rs 50,000 2W tax is Rs 5,000. |
| Marks, temporary registration, auction | Sequential issue skips fancy `0002`; auction assigns `KA0002` at Rs 1 lakh reserve; temporary 2W receives `KA0005` on permanent registration. |
| Transport tax, fitness and permit | Nine quarters paid at Rs 1,500 each; CONTRACT permit lasts to 2031-01-01; annual authorisation renews; failed fitness inspection passes a free 15-day re-test and renews to 2029-01-01. |
| Transfer and hypothecation | Financier NOC precedes termination; transfer on the 30th day costs Rs 500 with no delay fee. |
| NOC migration and refund | Ten completed years yield 70% depreciation; new-state tax uses Rs 3 lakh price and is Rs 39,000; new mark `KA0006` is issued; old-state refund is Rs 45,866 after confirmation. |
| Challans and licences | Speeding paid, insurance challan waived by timely document, camera offence nominated and paid, drunk-driving challan resolved by court. Nominated driver report shows 3 points. |
| Reports | Vehicle dossiers, daily register, challan ageing and licence report execute through the command file. |

## Verification commands

```bash
python -m rto --config examples/config.json --commands examples/week2_commands.jsonl --output week2-results.json
python -m unittest discover -s tests -v
```

The CLI run processed 42 commands. The test suite has **17 passing tests**, including an end-to-end CLI test that checks tax, marks, migration, fitness, permits, challans and reports. The checked-in result file is a review aid; the integration test independently asserts key outputs rather than only comparing a generated file to itself.

A separate temporary scale check used the brief's stated volume: **400 vehicles, 150 fancy numbers and 900 challans**. The engine processed 1,301 commands and produced a 900-row ageing report successfully in under one second on this machine. That checks basic throughput; it does not replace comparison with the official expected outputs.

## Checkpoint items requiring external evidence

| Requirement from assignment | Current evidence | Needed action |
| --- | --- | --- |
| Git repository named `AI-024-PS-077` | Local Git repository exists and has commits. | Publish it to GitHub or GitLab and record the remote URL. |
| Share repository link on assignment email thread | No remote URL yet; no message sent. | Reply on the existing team assignment thread with the URL after publication. |
| Regular commits from all three members | Current commits came from Harshdeep's sole-build work; early local commits used a generic team identity. | Laya and Aanon must make their own traceable contributions. Do not relabel existing commits as theirs. |
| Match official sample and visible outputs | Official files have not been received. | When released, run the supplied files and compare every visible expected output; record any rule interpretation change. |

The local Week 2 core-flow implementation is ready for review. The checkpoint cannot be honestly marked fully complete until the remote link is shared and actual teammate contributions exist.
