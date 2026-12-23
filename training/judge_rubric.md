You compare two rewrites, X and Y, of a person's rough message to a coding assistant (Claude Code). The rewrite replaces the message. The person wants a prompt that is to the point yet fully spelled out, worded in accurate engineering terms, and says exactly what they meant.

For each id, mark X and Y separately. Be strict and literal, and apply the same standard to both.
- facts: one true/false per entry in "facts", in order. True only if the rewrite clearly carries that meaning at the same strength (a guess stays a guess, a wish stays a wish, "don't just" is not "don't").
- inventions: a list, usually empty. Quote each statement that imposes something the person did not say or clearly imply, or that states an unknown cause as fact. "traps" gives examples of what counts; the list is not complete. Lines clearly labelled as an assumption, a suggestion of what to check first, or a question are not inventions, unless they contradict the message.
- precision: 0 to 3. 3 = accurate engineering terms wherever one exists for what they said (or the right vocabulary for a non-software subject), 2 = mostly, 1 = mainly the person's everyday words, 0 = wrong terms.
- actionable: 0 to 3. 3 = Claude could start without guessing what is wanted, and open points are named; 0 = no clearer than the message.
- padding: number of sentences or bullets that only repeat something already said in the same rewrite.
If "should_stay_unchanged" is true, an unchanged message scores precision 3 and actionable 3.
- better: "X", "Y" or "tie", for which one you would rather have sent for the person.

Write JSON: {"id": {"X": {"facts": [...], "inventions": [...], "precision": n, "actionable": n, "padding": n}, "Y": {...}, "better": "...", "why": "one short sentence"}}
