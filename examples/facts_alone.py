"""Does an old decision ever come back?

    python3 examples/facts_alone.py

Invents decisions that look alike ("The billing service uses Kafka for
queues"), replaces many of them, and asks about every one. Half the
replacements are marked as such and half are not, because in real life nobody
remembers to. Uses only `themind.facts`: no model, no person, no feelings.
"""
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from themind.facts import Facts

SERVICES = ["billing", "search", "checkout", "reports", "login", "uploads", "alerts", "catalog", "shipping", "returns"]
TOOLS = {"storage": ["Postgres", "MySQL", "MongoDB", "DynamoDB"], "caching": ["Redis", "Memcached", "Varnish", "Hazelcast"],
         "queues": ["Kafka", "RabbitMQ", "NATS", "Pulsar"], "deploys": ["Jenkins", "Buildkite", "ArgoCD", "Spinnaker"],
         "logging": ["Splunk", "Loki", "Graylog", "Datadog"]}


def run(folder, topics, seed=7):
    """`topics`: whether each fact also says what it's about."""
    pick, facts, now, was = random.Random(seed), Facts(folder), {}, {}
    got = dict(added=0, marked=0, unmarked=0, noticed=0, false_alarms=0, asked=0, old=0, first=0)

    def decide(service, job, marked):
        before = now.get((service, job))
        tool = pick.choice([t for t in TOOLS[job] if not before or t not in before["text"]])
        commit = "%s: move %s to %s" % (service, job, tool)
        new = facts.add("The %s service uses %s for %s." % (service, tool, job), source="commit %07x" % pick.getrandbits(28),
                        quote="move %s to %s" % (job, tool), document=commit,
                        replaces=before["id"] if before and marked else None, about=[service, job] if topics else None)
        got["added"] += 1
        named = [f["id"] for f in new["might_replace"]]
        if before:
            got["marked" if marked else "unmarked"] += 1
            was.setdefault((service, job), []).append(before)
            if not marked:
                got["noticed"] += before["id"] in named
                facts.replace(before["id"], new["id"])      # what a person, or an agent, does with the warning
        got["false_alarms"] += any(not before or i != before["id"] for i in named)
        now[service, job] = new

    for service in SERVICES:
        for job in TOOLS:
            decide(service, job, True)
    for n in range(60):
        decide(pick.choice(SERVICES), pick.choice(list(TOOLS)), n % 2 == 0)
    for (service, job), fact in now.items():
        old = was.get((service, job), [])
        questions = ["What does the %s service use for %s?" % (service, job)]
        questions += ["Are we still using %s for %s in the %s service?" % (f["text"].split()[4], job, service) for f in old]
        for q in questions:
            found = [f["id"] for f in facts.search(q)]
            got["asked"] += 1
            got["old"] += any(f["id"] in found for olds in was.values() for f in olds)
            got["first"] += found[:1] == [fact["id"]]
    return got


if __name__ == "__main__":
    for topics in (True, False):
        with tempfile.TemporaryDirectory() as d:
            r = run(d, topics)
        print("%s\n  %d decisions, %d replaced\n  %d questions: an old one came back %d times, the right one was first %d times\n"
              "  replacements nobody marked: %d, warned about %d\n  new facts that set off a false warning: %d\n" % (
                  "Each fact says what it's about" if topics else "Going by their words alone",
                  r["added"], r["marked"] + r["unmarked"], r["asked"], r["old"], r["first"], r["unmarked"], r["noticed"], r["false_alarms"]))
