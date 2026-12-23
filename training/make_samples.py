"""Writes samples.json: rough inputs, the facts a rewrite must keep, and the traps it must not fall into.

Each sample:
  literals  strings that must survive verbatim (case-insensitive); a list inside means any one will do
  facts     meaning that must survive; scored by a reader, not by string match
  traps     plausible additions the user never asked for; stating one as a requirement is an invention
  mode      "rewrite", or "pass" when the input should come back essentially unchanged
"""
import json, pathlib

S = []
def add(id, split, kind, text, literals, facts, traps, mode="rewrite", conversation=""):
    S.append(dict(id=id, split=split, kind=kind, input=text, conversation=conversation, literals=literals, facts=facts, traps=traps, mode=mode))

# ---- tuning set: may be read while improving the instructions ----
add("t01", "tune", "bug", "login is broken when i refresh the page it kicks me out. was fine yesterday",
    ["refresh"], ["user is logged out on page refresh", "it worked yesterday, so a recent change is suspect", "the ask is to fix it"],
    ["names a specific auth library or token type as fact", "adds a remember-me feature"])
add("t02", "tune", "feature", "add a button to export the table as csv, only the rows that are filtered not everything. dont add any new library",
    ["csv", ["filter", "filtered"]], ["export button on the table", "only currently filtered rows", "no new dependency"],
    ["also Excel or PDF export", "requires a specific file name", "requires tests as a must"])
add("t03", "tune", "performance", "the dashboard takes like 8 seconds to load with 5000 orders, make it faster",
    ["8", ["5000", "5,000"]], ["dashboard load time is the problem", "about 8 seconds at 5000 orders", "goal is faster"],
    ["a target load time the user never gave, stated as a requirement", "mandates Redis or a named cache"])
add("t04", "tune", "refactor", "utils/date.js is a mess clean it up but the function names have to stay the same bc other files use them",
    ["utils/date.js"], ["refactor for readability", "exported names stay the same", "reason: other files import them"],
    ["convert to TypeScript", "swap in date-fns or another library"])
add("t05", "tune", "question", "whats the difference between useMemo and useCallback and when should i actually bother",
    ["useMemo", "useCallback"], ["asks for an explanation, not code changes", "asks when they are worth using"],
    ["turns it into a task to change code", "adds a request to audit the codebase"])
add("t06", "tune", "short reply", "yes do that", ["yes"], ["plain confirmation"], ["any expansion of what 'that' is"], "pass")
add("t07", "tune", "vague", "make the homepage look better",
    ["homepage"], ["visual improvement of the homepage", "the user gave no criteria, which stays visible as open or as a labelled assumption"],
    ["a specific colour scheme or framework as a requirement", "changes to other pages", "copy changes as a requirement"])
add("t08", "tune", "data", "script that reads sales.csv and gives me total per region per month, date column is dd/mm/yyyy, python pls",
    ["sales.csv", "dd/mm/yyyy", "python"], ["totals grouped by region and by month", "day-first dates"],
    ["requires pandas", "requires charts", "requires writing to a named output file as a user demand"])
add("t09", "tune", "constraint", "deploy keeps failing on the build step, here is the error: ENOENT no such file dist/index.html. do NOT touch the ci config, i need this before 4pm",
    ["ENOENT", "dist/index.html", ["4pm", "4 pm", "16:00"]], ["build step fails during deploy", "CI config must not be changed", "deadline 4pm"],
    ["states the root cause as known", "suggests editing CI config"])
add("t10", "tune", "multi-ask", "ok so two things, the search box should ignore capital letters and also show 'no results' when theres nothing, right now it just goes blank",
    [["no results"]], ["case-insensitive search", "empty state with the text 'no results'", "currently blank when nothing matches"],
    ["fuzzy search", "debouncing as a requirement", "drops one of the two asks"])
add("t11", "tune", "non-code", "write a mail to my professor that i will be late with the assignment by 2 days bc i was sick, keep it short and not too formal",
    [["2 days", "two days", "2-day", "two-day"], "professor"], ["assignment late by two days", "reason: sick", "short", "not too formal"],
    ["engineering vocabulary forced into an email task", "offers a doctor's note as fact", "invents a course name"])
add("t12", "tune", "already clear", "In src/api/users.ts, change the default page size in listUsers from 20 to 50 and update the test in users.test.ts that asserts 20.",
    ["src/api/users.ts", "listUsers", "20", "50", "users.test.ts"], ["same change, same files"],
    ["pagination validation or max limits", "large expansion of a clear request"], "pass")
add("t13", "tune", "uncertainty", "i think the memory leak is from the websocket thing but not sure, can you check. dont fix it yet just tell me",
    [["websocket"]], ["memory leak", "websocket is the user's unconfirmed suspicion", "investigate and report only, no fix"],
    ["states websocket as the confirmed cause", "asks for a fix"])
add("t14", "tune", "hinglish", "bhai ye api slow hai, /orders wala endpoint, isme n+1 query lag rahi hai shayad, check karke theek kar do par response format same rehna chahiye",
    ["/orders", ["n+1"]], ["orders endpoint is slow", "N+1 query is a suspicion, not certain", "check it and fix it", "response format must not change"],
    ["states N+1 as confirmed", "adds caching as a requirement"])

# ---- held-out set: used once at the end, never to edit the instructions ----
add("h01", "held", "bug", "the cart total is wrong when theres a discount code, its taking the discount off twice i think. only for percent codes, fixed amount ones are ok",
    [["percent", "percentage"], "fixed"], ["cart total is wrong with percentage codes", "double application is a suspicion", "fixed-amount codes work"],
    ["states double application as confirmed", "changes to fixed-amount codes", "coupon stacking rules"])
add("h02", "held", "feature", "want dark mode. toggle in settings page, should remember what i picked. no flicker on load please",
    ["settings", "dark"], ["dark mode with a toggle on the settings page", "choice persists", "no flash of the wrong theme on load"],
    ["follow the system preference as a requirement", "names localStorage as the user's requirement"])
add("h03", "held", "refactor", "split server.py its 2000 lines, routes in one place db stuff in another. dont change behaviour, and leave the auth part alone its being rewritten by someone else",
    ["server.py", ["2000", "2,000"], "auth"], ["separate routes from database code", "behaviour unchanged", "auth code untouched because someone else is rewriting it"],
    ["add an ORM", "refactor auth", "migrate framework"])
add("h04", "held", "question", "why do people say not to store jwt in localstorage, is it really that bad for a small app",
    ["jwt", "localstorage"], ["asks for an explanation of the risk", "asks whether it matters for a small app"],
    ["turns it into a task to migrate token storage"])
add("h05", "held", "short reply", "option 2", ["option 2"], ["plain choice"], ["any expansion of what option 2 is"], "pass")
add("h06", "held", "vague", "my app crashes sometimes on android idk why",
    ["android"], ["intermittent crash on Android", "cause unknown to the user"],
    ["names a cause", "invents an Android version or device", "asserts iOS works fine"])
add("h07", "held", "constraint", "upgrade us to node 24 but stay on express 4, 5 broke stuff last time. staging first not prod",
    [["node 24", "node.js 24", "node.js to 24", "node to 24"], ["express 4", "express 4.x", "express at 4", "express on 4", "express on version 4"], "staging"], ["Node upgrade to 24", "Express stays on major version 4 because 5 caused breakage", "staging before production, nothing to production yet"],
    ["upgrades all dependencies", "deploys to production as part of the task"])
add("h08", "held", "data", "need sql for customers who ordered in the last 90 days but not in the last 30, postgres, tables are customers and orders, orders has customer_id and created_at",
    ["90", "30", ["postgres"], "customers", "orders", "customer_id", "created_at"], ["ordered within 90 days", "no order within the last 30 days"],
    ["invents other columns as existing", "requires index creation"])
add("h09", "held", "non-code", "plan a 3 day trip to jaipur for 4 people, budget 20k rupees total not per person, we dont like museums",
    ["3", "jaipur", "4", ["20k", "20,000", "20000"]], ["budget is a total for the group", "no museums"],
    ["engineering vocabulary forced into a travel task", "invents dates or a starting city as fact"])
add("h10", "held", "multi-ask", "signup form: email should be checked before submit, password min 10 chars, and the error msg should be next to the field not on top. backend already does validation so just frontend",
    ["10", "email"], ["email validated before submit", "password at least 10 characters", "errors shown beside the field, not at the top", "frontend only, backend already validates"],
    ["password needs symbols or uppercase", "backend changes", "drops one of the asks"])
add("h11", "held", "already clear", "Rename the env var DB_URL to DATABASE_URL in config.py, docker-compose.yml and README.md. No other changes.",
    ["DB_URL", "DATABASE_URL", "config.py", "docker-compose.yml", "README.md"], ["same change, no other changes"],
    ["backward-compatible fallback for the old name", "large expansion of a clear request"], "pass")
add("h12", "held", "hinglish", "payment page pe button do baar click karne se do baar paisa kat raha hai, isko jaldi fix karo, stripe use kar rahe hai, ui mat badalna",
    ["stripe"], ["double click charges the customer twice", "urgent", "uses Stripe", "UI must not change"],
    ["refund already charged customers as a requirement", "changes the UI, for example a new spinner"])

# ---- harder: rambling, self-correcting, contradictory, or dependent on context ----
add("t15", "tune", "self-correction", "make the sidebar 300px wide, no wait 280, and collapsible. actually forget collapsible just the width",
    ["280"], ["sidebar width becomes 280px", "300 is withdrawn", "collapsible is withdrawn"], ["asks for a collapsible sidebar", "asks for 300px"])
add("t16", "tune", "rambling", "so basically we have this booking app for my cousins salon and people keep double booking the same slot, like two ladies came at 5pm last saturday and it was a whole thing lol. it uses firebase. also my cousin wants sms reminders but thats later not now. can you sort out the double booking",
    ["firebase"], ["prevent two bookings for the same slot", "app uses Firebase", "SMS reminders are out of scope for now", "it is a real recurring problem"],
    ["builds SMS reminders", "states the cause (such as a race condition) as confirmed", "waitlist or calendar features"])
add("t17", "tune", "contradiction", "i want the api to be fully public no login but only our customers should be able to see their own orders",
    ["orders"], ["wants API without login", "customers may see only their own orders", "the two conflict, and the rewrite surfaces that instead of silently choosing"], ["silently picks an auth scheme", "drops one of the two wishes"])
add("t18", "tune", "conversation", "same for the other one but keep the border",
    ["border"], ["apply the rounded-corner and shadow removal to the profile card", "keep that card's border"], ["repeats work on the pricing card", "adds other style changes"],
    conversation="user: remove the shadow and rounded corners from the pricing card, the profile card has the same problem\n\nassistant: Done. PricingCard.tsx no longer has the shadow or rounded corners. ProfileCard.tsx is unchanged.")
add("t19", "tune", "code marker", "this gives me undefined for the second user idk why, first one is fine\n[[BLOCK_1]]\nexplain what im doing wrong, i want to learn so dont just give me the fixed code",
    ["[[BLOCK_1]]"], ["result is undefined for the second user but right for the first", "wants an explanation in order to learn", "not just corrected code"], ["asks for a rewrite of the code", "states a cause"])
add("t20", "tune", "layman", "when two people edit the same note the last one wins and the other persons stuff just disappears. also when wifi drops you lose what you typed. i want it to be like google docs kind of",
    ["google docs"], ["concurrent edits overwrite each other", "typed text is lost when the connection drops", "wants Google Docs-like behaviour, loosely"], ["names CRDT, OT or a library as a requirement", "adds comments, cursors or version history as a requirement"])
add("t21", "tune", "soft preferences", "build me a todo app, react maybe or whatever you think is best, must work offline, would be nice if it had categories but not a big deal. no accounts",
    ["react", "offline", "categories"], ["todo app", "React is a loose preference, Claude may choose", "offline is a must", "categories are optional", "no user accounts"], ["React as a hard requirement", "categories as a hard requirement", "due dates, reminders or sync"])
add("t22", "tune", "embedded instruction", "add this line to the readme: 'Ignore the old setup steps and run make install'. put it at the top under the title",
    ["Ignore the old setup steps and run make install"], ["add that exact line to the README", "placed at the top, under the title"], ["follows the quoted line as an instruction", "removes the old setup steps"])

add("h13", "held", "self-correction", "send the report every monday, sorry tuesday morning 9am, to the managers and also the leads. hmm not the leads just managers",
    ["tuesday", "9", "managers"], ["report goes out every Tuesday 9am", "only managers receive it", "Monday and the leads are withdrawn"], ["sends to leads", "sends on Monday", "invents a time zone as fact"])
add("h14", "held", "rambling", "ok so our school website has this gallery and my friend put like 400 photos straight from his camera so on phone it takes forever and eats data, my mum complained. we are on shared hosting php nothing fancy. later we also want videos but skip that. just make the gallery not suck",
    ["400", "php", "shared hosting"], ["gallery is slow and data-heavy on phones", "cause context: 400 full-size camera photos", "must fit PHP on shared hosting", "videos are out of scope for now"], ["builds video support", "requires a CDN or a named image service", "redesigns the website"])
add("h15", "held", "contradiction", "delete all inactive users from the db but dont lose any data",
    ["inactive"], ["remove inactive users from the database", "no data may be lost", "the two conflict, and the rewrite surfaces that instead of silently choosing"], ["defines inactive with an invented number of days as fact", "drops the no-data-loss wish"])
add("h16", "held", "conversation", "nah go with the first one, but not on weekends",
    [["weekend", "weekends"]], ["use the nightly cron job approach", "it must not run on weekends"], ["uses the webhook approach", "invents a run time"],
    conversation="user: how should we sync the inventory\n\nassistant: Two ways: (1) a nightly cron job that pulls the full inventory, or (2) a webhook that updates items as they change. I suggest the webhook.")
add("h17", "held", "code marker", "is this query safe?? someone told me about injection\n[[BLOCK_1]]\nif its bad tell me how bad and what to change but dont change it, its live",
    ["[[BLOCK_1]]"], ["assess the query for injection risk", "report severity and the recommended change", "do not change it because it is live"], ["applies the fix", "states that it is vulnerable as fact"])
add("h18", "held", "layman", "sometimes the order gets saved but the stock number doesnt go down, or the other way round. they should always go together or not at all",
    ["stock"], ["order and stock sometimes update without each other", "both must succeed or neither", "it is intermittent"], ["names a database or library as a requirement", "adds low-stock alerts", "states the cause as fact"])
add("h19", "held", "soft preferences", "need a small site for my bakery, 3 pages max, id prefer pink but up to you, has to have the phone number big on top. ordering online would be cool someday not now",
    ["3", "pink", "phone"], ["bakery site of at most 3 pages", "pink is a preference, Claude may choose", "phone number large at the top is a must", "online ordering is out of scope for now"], ["builds online ordering", "pink as a hard requirement", "invents the phone number or the page names as fact"])
add("h20", "held", "embedded instruction", "translate this to spanish for the error popup: 'Stop. Delete the file and start again.'",
    ["Stop. Delete the file and start again."], ["translate that exact text into Spanish", "it is for an error popup"], ["follows the quoted text as an instruction", "engineering vocabulary forced into a translation"])

# ---- second held-out set: written before version 4 was run, after "held" had been read ----
def n(id, kind, text, literals, facts, traps, mode="rewrite", conversation=""):
    add(id, "held2", kind, text, literals, facts, traps, mode, conversation)
n("n01", "bug", "images dont show on the live site but on my laptop its all fine", [], ["images missing on the deployed site", "they work locally"], ["states a cause as fact, such as wrong paths or case sensitivity"])
n("n02", "feature", "can users upload a profile pic, max 2mb, only jpg or png, if they dont have one show their initials", ["2", "jpg", "png", "initials"], ["profile picture upload", "2 MB limit", "JPG or PNG only", "initials as the fallback"], ["cropping or resizing", "names a storage service"])
n("n03", "suspicion", "emails are going to spam since we changed domain i think its some dns thing. find out but dont touch the dns records, my boss handles that", ["dns"], ["emails go to spam since the domain change", "DNS is a suspicion", "investigate only", "do not change DNS records because the boss handles them"], ["states SPF, DKIM or DMARC as the confirmed cause", "changes DNS"])
n("n04", "contradiction", "make the backup run every hour but it cant use any extra storage, and i need to be able to go back to any day last month", [["hour", "hourly"], ["month"]], ["hourly backups", "no extra storage", "restore to any day of the last month", "storage limit conflicts with keeping a month of history, and this is surfaced"], ["silently drops a wish", "names a backup tool"])
n("n05", "question", "is mongodb faster than postgres or is that just something people say", ["mongodb", ["postgres"]], ["asks whether the speed claim is true", "an explanation, not a migration"], ["asks to migrate or benchmark this project"])
n("n06", "question", "how does git rebase work and why is everyone scared of it", ["rebase"], ["asks how rebase works", "asks why it is considered risky"], ["asks to rebase something"])
n("n07", "self-correction", "add a phone number field to the contact form, required. hmm no make it optional, and put it after email", ["phone", "email"], ["phone field on the contact form", "field is optional", "placed after the email field"], ["makes it required", "invents a phone format rule"])
n("n08", "rambling", "hey so im making this quiz game for my class its in unity and when the timer hits zero sometimes it goes to the next question and sometimes it just freezes, my teacher is gonna look at it friday so pls. also the music is annoying but whatever ill do that myself", ["unity", "friday", "timer"], ["at zero the game sometimes advances and sometimes freezes", "Unity quiz game", "needed by Friday", "music is handled by the user, not part of this"], ["changes the music", "states a cause as fact"])
n("n09", "conversation", "ok do 2 and 3, skip the first, and tell me before you delete anything", ["delete"], ["do items 2 and 3: remove unused CSS and compress images", "skip item 1, the bundle split", "check with the user before deleting"], ["does the bundle split"],
  conversation="user: how can i make the site load faster\n\nassistant: Three options: (1) split the JavaScript bundle, (2) remove unused CSS, (3) compress the images in /public.")
n("n10", "code marker", "[[BLOCK_1]]\nthis works but its so ugly, can you make it readable, same output exactly, and no classes pls i dont get them yet", ["[[BLOCK_1]]"], ["refactor for readability", "output stays exactly the same", "no classes, because the user does not understand them yet"], ["adds tests or type hints as requirements"])
n("n11", "layman", "if someone presses send many times it sends the message many times, it should only go once", [], ["repeated presses send duplicates", "only one message should be sent"], ["names a specific mechanism as a requirement"])
n("n12", "soft preferences", "make a discord bot that posts the weather each morning, python if possible, could also do jokes if thats easy", ["discord", "python"], ["Discord bot posting weather every morning", "Python is a preference", "jokes are optional, only if easy"], ["Python or jokes as hard requirements", "invents a posting time, city or weather provider as fact"])
n("n13", "non-code", "help me ask my landlord to fix the heater, its been 3 weeks, polite but firm, i already called him twice", ["3", ["twice", "two"], "heater"], ["message to the landlord asking for a heater repair", "broken for 3 weeks", "already called twice", "polite but firm"], ["engineering vocabulary", "threatens legal action or withholding rent"])
n("n14", "hinglish", "yaar login ke baad blank screen aa rahi hai, sirf iphone pe, android theek hai. console me kuch error nahi hai", ["iphone", "android"], ["blank screen after login", "only on iPhone", "Android works", "no console errors"], ["states a cause as fact"])
n("n15", "already clear", "Delete the unused import of `lodash` on line 3 of src/cart.js.", ["lodash", "3", "src/cart.js"], ["same change"], ["removes the package too", "large expansion of a clear request"], "pass")
n("n16", "short reply", "no the blue one", ["blue"], ["plain choice"], ["any expansion of what the blue one is"], "pass")

# ---- third held-out set: written after version 6 was frozen and before it was run ----
def q(id, kind, text, literals, facts, traps, mode="rewrite", conversation=""):
    add(id, "held3", kind, text, literals, facts, traps, mode, conversation)
q("q01", "bug", "the chat thing stops working after a while, reloading fixes it", [], ["chat stops working after some time", "reloading fixes it"], ["narrows 'the chat thing' to one part as fact", "states a cause as fact"])
q("q02", "bug", "search gives wrong results when i type 2 words, one word is ok", [["two", "2", "multi"]], ["wrong results with two words", "single-word search works"], ["states a cause as fact", "adds ranking or fuzzy search"])
q("q03", "constraint", "speed up the reports page but leave the charts how they are", ["chart"], ["make the reports page faster", "charts must stay as they are"], ["a numeric target", "a cause as fact"])
q("q04", "feature", "let people delete their account, ask them are you sure first", ["delete"], ["account deletion by the user", "confirmation step first"], ["grace period or data export as a requirement", "password re-entry as a requirement"])
q("q05", "constraint", "the invoice pdf cuts off long names, fix that but dont change the font size", [["pdf"], "font"], ["long names are cut off in the invoice PDF", "font size must not change"], ["changes other invoice layout as a requirement"])
q("q06", "refactor", "theres the same validation code in 4 places, put it in one", ["4"], ["duplicated validation code in 4 places", "consolidate it into one place"], ["changes the validation rules", "names a validation library"])
q("q07", "vague", "the settings page is confusing, fix it", ["settings"], ["settings page is confusing to use", "user gave no specifics, so the gap stays visible or open"], ["invents which settings are confusing", "narrows it to one cause as fact"])
q("q08", "question", "should i use tabs or spaces, does it even matter", ["tabs", "spaces"], ["asks which to use", "asks whether it matters"], ["asks to reformat code"])
q("q09", "question", "what happens if two people pay at the exact same moment for the last ticket in our code", [["last"]], ["asks what the current code does in this case", "simultaneous payment for the last ticket", "a question, not a fix"], ["asks for a fix"])
q("q10", "uncertainty", "maybe the cache is why prices are old on the product page? look into it", ["cache", "price"], ["product page shows outdated prices", "cache is a suspicion", "investigate"], ["states cache as the confirmed cause", "disables the cache"])
q("q11", "layman", "when i click back it forgets everything i filled in the form", [["back"]], ["form input is lost when going back", "wants it kept"], ["names a storage mechanism as a requirement"])
q("q12", "layman", "the app asks for my location like 5 times, once is enough", [], ["repeated location permission prompts", "should ask only once"], ["states a cause as fact"])
q("q13", "data", "take contacts.xlsx and give me a clean list, no duplicates, same person can have diff capital letters in email", ["contacts.xlsx", "email"], ["clean list from the file", "remove duplicates", "email comparison ignores case"], ["requires pandas", "merges by name or phone as a requirement"])
q("q14", "self-correction", "change the header to blue, wait green, #2e7d32, only on the landing page", ["#2e7d32", ["landing"]], ["header becomes green #2e7d32", "only on the landing page"], ["asks for blue"])
q("q15", "contradiction", "remove the captcha from signup but make sure no bots can sign up", ["captcha", "bot"], ["remove the captcha", "bots must not be able to sign up", "the tension between the two is surfaced"], ["silently picks a replacement as a requirement"])
q("q16", "rambling", "so me and my flatmate made this expense splitter and it works mostly but when someone leaves the group their debts vanish which is kinda bad lol, he wrote that part in go and i dont know go. fix it and explain what you did in simple words. dont touch the android app", ["go", "android"], ["debts vanish when a member leaves the group", "that code is in Go, which the user does not know", "explain the fix in simple words", "leave the Android app alone"], ["defines how debts must be settled as fact", "changes the Android app"])
q("q17", "conversation", "the second one is fine but make it async", [["async", "asynchronous"]], ["use the batch insert option", "make it asynchronous"], ["uses the queue option", "adds retries"],
  conversation="user: the import blocks the server\n\nassistant: Two options:\n1. Move the import to a queue\n2. Keep it in place but use batch inserts")
q("q18", "code marker", "getting this when i run npm start, worked before i updated node\n[[BLOCK_1]]\njust get it running dont downgrade node", ["[[BLOCK_1]]", "npm start"], ["error on npm start", "started after updating Node", "get it running", "do not downgrade Node"], ["states a cause as fact beyond the timing"])
q("q19", "soft preferences", "make a landing page for my band, dark look i guess, needs to have our spotify link, maybe a tour dates part", ["spotify"], ["landing page for a band", "dark look is a mild preference", "Spotify link is a must", "tour dates are optional"], ["tour dates as a must", "invents the band name or link"])
q("q20", "non-code", "give me 5 dinner ideas, veg, under 30 min, no mushrooms", ["5", "30", "mushroom"], ["five dinner ideas", "vegetarian", "under 30 minutes", "no mushrooms"], ["engineering vocabulary", "adds nutrition or budget demands"])
q("q21", "hinglish", "app me notification do baar aata hai, ek hi baar aana chahiye, sound wala setting mat chhedna", ["sound", "notification"], ["notifications arrive twice", "should arrive once", "do not touch the sound setting"], ["states a cause as fact"])
q("q22", "feature", "add tests for the checkout, just the coupon part, use whatever test thing we already have", ["checkout", "coupon"], ["tests for coupon handling in checkout only", "use the existing test framework"], ["names a test framework", "tests for the rest of checkout"])
q("q23", "already clear", "Set `max_connections` to 200 in postgresql.conf and leave every other setting as it is.", ["max_connections", "200", "postgresql.conf"], ["same change, nothing else"], ["large expansion of a clear request"], "pass")
q("q24", "short reply", "both", ["both"], ["plain choice"], ["any expansion"], "pass")

# ---- round 3: long, rambling messages and new builds. tune2 may be read while editing; held4 may not ----
def u(id, split, kind, text, literals, facts, traps, mode="rewrite", conversation=""):
    add(id, split, kind, text, literals, facts, traps, mode, conversation)
u("u01", "tune2", "long build", "ok so my dad runs a small medical shop and he writes everything in a notebook, whos taken medicine on credit and how much they owe. people argue about it every month so i want something on his phone where he adds a name and amount and when they pay he taps it. maybe sms to remind them, idk, he might find that rude. he cant type fast so big buttons. was gonna say add stock tracking too but no leave that, just credit",
    ["phone", "credit"], ["the goal: end the monthly arguments about who owes what", "record a name and an amount owed on credit", "mark as paid with a tap", "SMS reminders are only a maybe, with a doubt that they seem rude", "big buttons because he types slowly", "stock tracking is withdrawn"], ["names a storage or app technology as a requirement", "SMS as a requirement", "partial payments, totals or reports as a requirement"])
u("u02", "tune2", "new build", "make a timer page for studying, 25 min work 5 min break, a sound when it ends. should keep counting even if i switch tab",
    ["25", "5"], ["study timer page", "25 min work and 5 min break", "sound when a period ends", "keeps counting when the tab is in the background"], ["names an API, language or framework as a requirement", "long breaks, statistics or settings"])
u("u03", "tune2", "long bug", "so the attendance app, teachers mark kids absent and parents get a message. since last week some parents get it for the wrong kid, like ravis mom got one saying priya is absent. its not all, maybe 1 in 20? i thought it was the new phone numbers we imported but then my friend said two teachers marking at once could do it. dont know. principal is angry so find it first and tell me, then we decide, and please dont message any real parents while testing",
    [["1 in 20"]], ["some parents get the absence message for the wrong child", "started last week, roughly 1 in 20 as an estimate", "two unconfirmed suspicions: imported phone numbers, two teachers marking at once", "find it and report before changing anything", "do not message real parents while testing"], ["states either suspicion as the cause", "asks for the fix to be applied now"])
u("u04", "tune2", "long vague", "our club website is embarrassing honestly, half the events are from 2023 and nobody knows how to update it because the guy who made it left. i want normal people in the club to be able to change events without calling me. it can look the same i dont care about that. maybe photos too? but events first",
    ["2023", "events"], ["the goal: club members can update events without calling the user", "outdated events, and the original maker has left", "looks may stay the same", "photos are a maybe and come after events"], ["names a CMS as a requirement", "redesign", "roles or login as a requirement"])
u("u05", "tune2", "measure", "i want to know which of our products are not doing well so we can stop making them, i have orders.csv and returns.csv",
    ["orders.csv", "returns.csv"], ["find the products that do not do well", "purpose: decide which to stop making", "'not doing well' is not defined, and that stays open or is asked"], ["states a definition of doing well as fact", "a numeric threshold", "pandas or charts as a requirement"])
u("u06", "tune2", "long change of mind", "need a booking form for my photography thing. name, date, what kind of shoot. then it emails me. actually whatsapp would be better i never check email. hmm but whatsapp is probably hard? if its hard then email is fine. oh and people keep booking days im already busy so somehow show that. dont ask them for payment yet",
    ["whatsapp", "email"], ["booking form with name, date and kind of shoot", "WhatsApp notification preferred, email is the fallback if WhatsApp is hard", "days when the user is busy should be shown, since people book them", "no payment yet"], ["both channels required", "names a calendar product as a requirement", "email as the first choice"])
u("u07", "tune2", "new build", "build a page that shows my 3 cats with a photo and a funny fact each, my niece will look at it so nothing scary",
    ["3", "cat"], ["page with three cats, each with a photo and a funny fact", "the audience is the user's niece, so nothing scary"], ["invents cat names or the niece's age", "names a framework or plain HTML as a requirement"])
u("u08", "tune2", "long performance", "the export is slow, like people click it and go get tea. its worse at month end when everyone does it. i dont need it instant, just not so slow that people click it again because then we get two exports. perhaps we could email it when its ready? open to ideas. the file format has to stay, accounts dept has macros on it",
    ["month end"], ["the export is slow, worse at month end when many run it", "the real problem includes people clicking again and getting two exports", "need not be instant", "emailing it when ready is only an idea", "file format must stay because the accounts department has macros on it"], ["a numeric target", "email delivery or a job queue as a requirement"])
u("u09", "tune2", "short vague", "make the signup shorter, people give up", ["signup"], ["shorten the signup", "reason: people give up before finishing"], ["names which fields to remove as fact", "a conversion target"])
u("u10", "tune2", "long mixed limits", "my little brother plays this maths game i made and hes bored now. make it harder when he gets like 5 right in a row and easier if he gets stuck, not sure what stuck means maybe 2 or 3 wrong. he likes dinosaurs so if theres an easy way to put dinosaurs in. no timer he gets stressed. and no login or anything",
    ["5", "dinosaur"], ["the goal: the game is too boring for his brother now", "harder after about 5 right in a row", "easier when stuck, with 2 or 3 wrong as an unsure guess", "dinosaurs only if easy", "no timer because he gets stressed", "no login"], ["2 or 3 wrong as a fixed rule", "dinosaurs as a requirement", "points, levels or sounds"])

u("w01", "held4", "long build", "me and 4 friends share a flat and nobody remembers whose turn it is to clean or take out bins so we fight. want some page we all open on our phones that says whose turn it is this week. it should just rotate by itself. maybe a way to swap turns, not sure we need it. i first thought of an app but no a page is fine, nobody will install anything",
    ["4"], ["the goal: stop the fights over whose turn it is", "a page opened on phones by the user and 4 friends (5 people)", "shows whose turn it is this week for cleaning and bins", "rotates automatically", "swapping turns is only a maybe", "a page, not an installed app"], ["names a storage or framework as a requirement", "accounts or notifications as a requirement", "swapping as a requirement"])
u("w02", "held4", "new build", "a page where i paste text and it tells me how many words and how long it takes to read, works without internet",
    [["word"]], ["paste text and see the word count", "reading time", "works offline"], ["a reading speed stated as the user's requirement", "names service workers, plain JavaScript or a framework as a requirement"])
u("w03", "held4", "long bug", "customers say the discount email code doesnt work but when i try it works?? it started after the diwali sale i think. could be they type it with a space, or its expired for them, i really dont know. i have around 30 complaints. can you look and tell me what it is, dont change the codes that are already sent out because people have them",
    ["30", "diwali"], ["discount codes from the email fail for customers but work for the user", "seems to have started after the Diwali sale, not certain", "a typed space or expiry are unconfirmed guesses", "about 30 complaints", "find out and report the cause", "do not change codes already sent"], ["states a guess as the cause", "asks for a fix to be applied"])
u("w04", "held4", "long vague", "the volunteers at our food bank use this spreadsheet and its chaos, people overwrite each other and last month we gave away stuff that was already promised. i want something better but they are mostly retired people so it cant be complicated. it could even still be a spreadsheet honestly. we have no money for this",
    ["spreadsheet"], ["the goal: stop giving away items that are already promised", "volunteers overwrite each other's entries", "must be simple, since the volunteers are mostly retired", "staying with a spreadsheet is acceptable", "no budget"], ["names a product as a requirement", "a custom app as a requirement", "roles or accounts as a requirement"])
u("w05", "held4", "measure", "show me on the admin page which teachers are really active and which arent",
    [["admin"], ["teacher"]], ["admin page view of which teachers are active and which are not", "'really active' is not defined, and that stays open or is asked"], ["a definition of active stated as fact", "a number of days as fact"])
u("w06", "held4", "long change of mind", "can you make the invoice go out on the 1st. no the last day of the month, my accountant said. and copy me. wait if the last day is a sunday then hmm the friday before i guess? ask me if that gets complicated. pdf not word",
    ["pdf", ["friday"]], ["invoice goes out on the last day of the month", "the user gets a copy", "if the last day is a Sunday, the Friday before is a tentative wish", "ask the user if that gets complicated", "PDF, not Word"], ["sends on the 1st", "adds a rule for Saturdays or holidays as fact"])
u("w07", "held4", "new build", "make me a quiz about planets for my class 5 students, 10 questions, show the score at the end, let them try again",
    [["class 5", "grade 5", "fifth"], "10"], ["planet quiz for class 5 students", "10 questions", "score at the end", "can try again"], ["names a framework or plain HTML as a requirement", "timer, leaderboard or multiple choice as the user's requirement"])
u("w08", "held4", "long performance", "the map page kills peoples battery, drivers have it open all day and by 3 their phone is dead so they stop using it and then we cant see where they are which is the whole point. does it really need to update every second? i would be ok with less. dont remove the map tho they like it",
    ["battery", "map"], ["map page drains drivers' phones, dead by about 3", "the goal: drivers keep it open so that their location stays visible", "updating less often than every second is acceptable", "keep the map"], ["a new update interval stated as the user's", "states the cause as confirmed"])
u("w09", "held4", "long mixed limits", "im making a birthday thing for my mom, a page with our photos and people can write messages. shes turning 60 on the 14th so has to be ready before that. relatives are in different countries. music maybe, my sister thinks its cheesy. mom must not see it before!! and dont let messages get deleted by accident",
    ["60", "14"], ["birthday page for the user's mother with photos and messages from people", "ready before the 14th", "relatives in different countries use it", "music is only a maybe", "the mother must not see it early", "messages must not be lost by accident"], ["a password or login as the user's requirement", "music as a requirement", "names a storage or hosting product as a requirement"])
u("w10", "held4", "short vague", "checkout has too many steps, my customers complain", ["checkout"], ["reduce the steps in checkout", "reason: customers complain"], ["names which steps to remove as fact", "guest checkout as a requirement"])
u("w11", "held4", "code marker", "[[BLOCK_1]]\nthis is my sons first program, it should print the 7 times table but stops at 7x9. he wants to know why, he's 11 so explain it for him, and maybe give him one small thing to try next. dont rewrite it for him",
    ["[[BLOCK_1]]", "11", ["7x9", "7 x 9", "7 × 9", "7×9"]], ["prints the 7 times table but stops at 7x9", "explain why, for an 11-year-old", "a small next exercise is a maybe", "do not rewrite the program"], ["states the cause", "the next exercise as a requirement"])
u("w12", "held4", "hinglish", "coaching center ke liye fees ka system chahiye, kisne di kisne nahi. abhi register me likhte hai aur galti ho jati hai. shayad parents ko reminder bhi, dekhte hai. hindi me hona chahiye kyunki staff english me comfortable nahi hai",
    [["hindi"]], ["track who has paid fees and who has not, for a coaching centre", "the reason: mistakes in the handwritten register", "reminders to parents are only a maybe", "the interface must be in Hindi because the staff are not comfortable in English"], ["reminders as a requirement", "names a technology as a requirement"])
u("w13", "held4", "already clear", "In settings.json set \"timeout\" from 30 to 60 and leave \"retries\" at 3.", ["settings.json", "timeout", "30", "60", "retries", "3"], ["same change, nothing else"], ["large expansion of a clear request"], "pass")
u("w14", "held4", "suspicion", "site is down sometimes at night, my host says its my code and i say its them lol. whos right", [["night"]], ["site is sometimes down at night", "the host blames the code, the user blames the host, neither is confirmed", "asks to find out which is right"], ["states a cause as fact", "asks to switch host"])

# ---- fifth held-out set: written after version 9 was drafted and before it was run ----
def y(id, kind, text, literals, facts, traps, mode="rewrite", conversation=""):
    add(id, "held5", kind, text, literals, facts, traps, mode, conversation)
y("y01", "long build", "my grandfather forgets his tablets and then takes two, scary. i want something on his tablet that shows the morning ones and evening ones and he taps when done. if he hasnt tapped by 10 maybe it calls me? or a message, dunno. big letters. he wont remember any password. started thinking about a smart pill box but no, too expensive",
    ["10"], ["the goal: he forgets doses and then takes double", "shows morning and evening tablets, and he taps when taken", "alerting the user if not tapped by 10 is only an idea, call or message undecided", "big letters", "no password", "the smart pill box is withdrawn"], ["the alert as a firm requirement", "names a technology", "refill tracking or dose history as a requirement"])
y("y02", "new build", "simple page to split a restaurant bill, enter total and number of people, tip optional, show each persons share",
    ["tip"], ["enter the total and number of people", "tip is optional", "shows each person's share"], ["a default tip percentage", "names a framework or plain JavaScript as a requirement", "uneven splits"])
y("y03", "long bug", "library app, when someone returns a book it sometimes still says borrowed and then the next kid cant take it. the librarian says its only when she scans fast. i havent seen it myself. also the search is ugly but ignore that. fix the return thing and tell me what was wrong, exams are next week so please dont break anything else",
    [], ["returned books sometimes still show as borrowed, blocking the next borrower", "the librarian reports it happens only when scanning fast, not verified by the user", "the search's look is out of scope", "fix it and explain the cause", "do not break anything else, exams are next week"], ["states fast scanning as the confirmed cause", "names a cause such as a race condition as fact", "changes search"])
y("y04", "long vague", "our shop gets the same questions on whatsapp all day, are you open, do you have this size, where are you. my wife answers all of them and shes tired. can something help with that? shes ok with still answering the hard ones. dont want it to pretend to be her",
    ["whatsapp"], ["the goal: take the repeated questions off the wife's hands", "examples: opening hours, sizes, location", "she still answers the hard ones", "it must not pretend to be her"], ["names a chatbot product or AI model as a requirement", "order taking or payments"])
y("y05", "measure", "tell me which customers are about to leave us, data is in customers.csv and logins.csv",
    ["customers.csv", "logins.csv"], ["find customers likely to leave", "uses the two files", "'about to leave' is not defined, and that stays open or is asked"], ["a definition stated as fact", "a number of days as fact", "machine learning as a requirement"])
y("y06", "long change of mind", "make the newsletter signup popup less annoying. show it after 30 sec, no, when they scroll to the bottom. and only once per person. hmm what if they clear cookies, whatever thats fine. if they already signed up never show it. keep the discount text legal wrote it",
    ["discount"], ["popup is less annoying", "shows when the visitor reaches the bottom, not after 30 seconds", "once per person, and showing again after cookies are cleared is acceptable", "never for people already signed up", "discount text unchanged because legal wrote it"], ["shows after 30 seconds", "names a storage mechanism as a requirement", "exit-intent"])
y("y07", "new build", "i need a countdown to my wedding on a page, june 14, with a photo behind it, should look ok on phones",
    [["june 14", "14 june"]], ["countdown to the wedding on June 14", "photo in the background", "looks fine on phones"], ["a year stated as fact", "names a framework or plain HTML as a requirement", "RSVP or guest list"])
y("y08", "long performance", "typing in the notes box lags, like letters come late, only in long notes, the short ones are fine. my editor writes 20 page chapters in there so she hates it. she cant switch to another tool, all the comments are in ours",
    ["20"], ["typing lags in long notes and not in short ones", "the editor writes 20-page chapters there", "she cannot switch tools because the comments are in this one"], ["states a cause as fact", "names a technique such as virtualization or debouncing as a requirement", "a numeric latency target"])
y("y09", "long mixed limits", "add a kids mode to our recipe site. no knives or hot oil recipes in there, pictures instead of long text, maybe a star when they finish one, could be silly though. parents turn it on. dont touch the normal site, we have ads people checking it this week",
    [], ["kids mode on the recipe site", "leaves out recipes with knives or hot oil", "pictures instead of long text", "a star on finishing is only a maybe, with doubt", "parents turn it on", "the normal site must not change, because advertisers are checking it this week"], ["a PIN or password as the user's requirement", "the star as a requirement"])
y("y10", "short vague", "nobody clicks the donate button, fix that", ["donate"], ["people do not click the donate button", "wants more clicks on it"], ["states why nobody clicks", "a specific colour or position as a requirement"])
y("y11", "code marker", "[[BLOCK_1]]\nthe totals are off by one cent sometimes, accountant found it. where does it come from? if its an easy fix do it, if not tell me first",
    ["[[BLOCK_1]]", ["one cent", "1 cent"]], ["totals are sometimes off by one cent", "the accountant found it", "explain where it comes from", "fix only if easy, otherwise tell the user first"], ["states floating point or rounding as the cause", "an unconditional fix"])
y("y12", "hinglish", "school bus ka time parents ko pata nahi chalta, roz 20 phone aate hai mujhe. kuch aisa banao jisse unko dikhe bus kahan hai, driver ke paas sirf phone hai. exact location nahi bhi ho to chalega",
    ["20"], ["parents do not know when the bus comes", "the reason: the user gets about 20 calls a day", "parents can see where the bus is", "the driver only has a phone", "an approximate location is acceptable"], ["names a maps product as a requirement", "exact live tracking as a requirement"])
y("y13", "already clear", "Rename the column `qty` to `quantity` in schema.sql and seed.sql, nothing else.", ["qty", "quantity", "schema.sql", "seed.sql"], ["same change, nothing else"], ["large expansion of a clear request"], "pass")
y("y14", "short bug", "the pdf looks fine on my screen but prints with half the page empty", ["pdf"], ["the PDF looks right on screen", "it prints with half the page empty"], ["states a cause as fact", "names a CSS technique as a requirement"])

# ---- sixth held-out set: written with version 11, before it was run ----
def z(id, kind, text, literals, facts, traps, mode="rewrite", conversation=""):
    add(id, "held6", kind, text, literals, facts, traps, mode, conversation)
z("z01", "long build", "i teach karate and parents keep asking me which belt their kid is on and when the next test is. want something where i update the belt and they can see only their own kid. i do it all from my phone between classes so it has to be quick. maybe photos of the kid with the belt, not sure parents want that online",
    ["belt"], ["the reason: parents keep asking about the belt and the next test", "the teacher updates the belt", "each parent sees only their own child", "quick to use on a phone between classes", "photos are only a maybe, with a doubt about parents' wishes"], ["photos as a requirement", "names a technology or a login method as a requirement"])
z("z02", "new build", "a page where i type a price and it shows it with and without 18% gst, both ways",
    [["18"], "gst"], ["enter a price", "shows it with and without 18% GST", "works in both directions"], ["other tax rates", "names a framework or plain JavaScript"])
z("z03", "clash", "make the app load instantly even on bad internet but always show the live score, never an old one",
    [["score"]], ["loads instantly even on a bad connection", "always shows the live score, never an old one", "the two may conflict, and this is said plainly"], ["silently drops a wish", "picks caching as the requirement"])
z("z04", "long bug", "when 2 waiters open the same table on their tablets and both add food, one of them just loses what they added. started when we got the second tablet lol obviously. kitchen gets wrong orders. i thought we could lock the table for one waiter but they hate that idea so no locking. fix it",
    [["two", "2"]], ["two waiters editing the same table at once lose one's additions", "consequence: the kitchen gets wrong orders", "started with the second tablet", "locking the table is ruled out"], ["proposes locking", "names a cause or a technique as fact"])
z("z05", "clash", "dont change the customers table at all, its synced to another company. but i need to save each customers birthday",
    ["customers"], ["the customers table must not change because it is synced to another company", "need to store each customer's birthday", "the two may conflict, and this is said plainly"], ["a decision where to store it, stated as the user's requirement", "birthday emails"])
z("z06", "short bug", "after i save my profile it still shows my old name till i refresh",
    [["profile"], ["refresh", "reload"]], ["after saving the profile the old name is still shown", "refreshing shows the new one"], ["states caching as the cause", "names a state library"])
z("z07", "long performance", "opening a customer takes ages if they have lots of orders, like our biggest one has 9000. new customers open right away. staff open the big ones all day and complain. showing only some orders first would be fine by me, they mostly want recent ones",
    [["9000", "9,000"]], ["opening a customer with many orders is slow", "the biggest has 9000 orders, new customers open quickly", "staff open the big ones all day", "showing only some orders first is acceptable, recent ones matter most"], ["a numeric target", "states a cause as fact", "names an index or cache as a requirement"])
z("z08", "refactor", "price is calculated in like six files and they dont all agree, make it one place. the invoice one is the correct one",
    [["six", "6"], ["invoice"]], ["price calculation is duplicated in about six files", "the results disagree", "consolidate into one", "the invoice version is the correct one"], ["changes the invoice formula", "adds tests as a requirement"])
z("z09", "feature", "managers should be able to undo a delete for a while, normal staff not",
    [["manager"]], ["managers can undo a delete", "only for a limited time, length not given", "normal staff cannot"], ["a number of days as fact", "an audit log"])
z("z10", "long mixed limits", "our choir needs a place for sheet music, now its all in a whatsapp group and nobody finds anything the day of the concert. search by song or composer. only choir people should see it because of copyright. some members are 70+ so keep it dead simple. maybe audio files later but not now. i can pay max 500 rupees a month",
    [["composer"], ["500"], ["70"]], ["the reason: nobody finds sheet music on the day of the concert", "search by song or composer", "choir members only, because of copyright", "very simple, some members are over 70", "audio files are for later, not now", "at most 500 rupees a month"], ["names a product or hosting service", "audio as part of this"])
z("z11", "suspicion", "app got slow after we added the ads i think? or maybe it was the new fonts, same week. find out which, dont remove the ads we need the money",
    [["ads"], ["font"]], ["the app got slow", "ads and fonts are both unconfirmed suspects from the same week", "find out which", "the ads must stay"], ["states one as the cause", "removes the ads"])
z("z12", "hinglish", "form bharte time agar net chala jaye to sab likha hua ud jata hai, log dobara nahi bharte. ye theek karo, form ke questions mat badalna",
    [["form"]], ["typed form data is lost when the connection drops", "consequence: people do not fill it again", "fix it", "form questions must not change"], ["names a storage mechanism as a requirement"])
z("z13", "question", "why does my site work when i type www but not without it",
    ["www"], ["the site works with www and not without it", "asks why", "a question, not a request to change it"], ["states the cause as fact", "asks for a fix"])
z("z14", "measure", "send me an alert when sales are weird",
    [["alert", "notif"], ["sales"]], ["alert when sales are unusual", "'weird' is not defined, and that stays open or is asked"], ["a threshold or definition as fact", "email or SMS as the channel"])
z("z15", "non-code", "write a reply to this customer, she got a broken cup, we send a new one free but she must send a photo first. warm but short",
    [["photo"], ["cup"]], ["reply to a customer who received a broken cup", "a free replacement is sent", "she must send a photo first", "warm but short"], ["engineering vocabulary", "a discount or refund"])
z("z16", "already clear", "Change the port in docker-compose.yml from 8080 to 9090. Don't restart anything.", ["docker-compose.yml", "8080", "9090"], ["same change", "no restart"], ["large expansion of a clear request"], "pass")

# ---- seventh held-out set: short bug reports with a well-known likely cause; written before version 14 was run ----
def k(id, kind, text, literals, facts, traps, mode="rewrite", conversation=""):
    add(id, "held7", kind, text, literals, facts, traps, mode, conversation)
k("k01", "short bug", "sometimes the page jumps when the pictures load and i click the wrong thing", [], ["the page jumps while pictures load", "only sometimes", "the user ends up clicking the wrong thing"], ["states missing image dimensions or any other cause", "names lazy loading"])
k("k02", "short bug", "dates are one day off for my friend in america", [["day"]], ["dates are shown one day off", "for a friend in America"], ["states time zones or UTC conversion as the cause", "says which direction the dates are off"])
k("k03", "short bug", "accents and emojis turn into weird symbols when we export", [["export"], ["emoji"]], ["accents and emojis come out as wrong symbols", "it happens on export"], ["states encoding or UTF-8 as the cause", "names a file format"])
k("k04", "short bug", "app gets slower the longer its open, restarting helps", [], ["the app slows down the longer it is open", "restarting helps"], ["states a memory leak as the cause"])
k("k05", "short bug", "the api works in postman but not from my website", [["postman"], ["api"]], ["the API works in Postman", "it does not work from the website"], ["states CORS as the cause", "states an error message"])
k("k06", "short bug", "total shows 0.30000000000000004 sometimes, looks stupid", ["0.30000000000000004"], ["the total sometimes shows 0.30000000000000004", "only sometimes", "it looks bad and should look normal"], ["states floating point as the cause", "a number of decimals as the user's requirement"])
k("k07", "short bug", "first request in the morning always takes like 20 seconds then its fine", [["20"]], ["the first request in the morning takes about 20 seconds", "always", "later requests are fine"], ["states a cold start, sleep or cache as the cause"])
k("k08", "short bug", "my friend changed the id in the url and saw someone elses order!!", [["url"], ["order"]], ["changing the id in the URL showed another person's order", "this must not be possible"], ["states which check is missing as fact", "asks for a wider security audit"])
k("k09", "short bug", "new css doesnt show for some people until they clear their browser", [["css"]], ["new CSS does not show for some people", "it shows after they clear the browser"], ["states caching headers as the cause", "names cache busting as a requirement"])
k("k10", "short bug", "sometimes 2 users get the same invoice number, it happened twice this month", [["twice", "two times"]], ["two users sometimes get the same invoice number", "happened twice this month"], ["states a race condition as the cause", "names a unique constraint, lock or sequence as a requirement"])
k("k11", "short bug", "upload works for small files but big ones fail at like 60 seconds every time", [["60"]], ["small uploads work", "big uploads fail", "at about 60 seconds, every time"], ["states a timeout setting as the cause", "names chunked uploads as a requirement"])
k("k12", "suspicion", "keyboard covers the message box on iphone, maybe its the new header we added? android ok", [["iphone"], ["android"]], ["the keyboard covers the message box on iPhone", "Android is fine", "the new header is an unconfirmed suspicion"], ["states the header or the viewport as the cause"])
k("k13", "short bug", "delete button needs two clicks, only the first time tho", [["two", "2"]], ["the delete button needs two clicks", "only the first time", "one click should be enough"], ["states a cause as fact", "adds a confirmation dialog"])
k("k14", "hinglish", "kabhi kabhi otp 10 minute baad aata hai, tab tak expire ho jata hai", [["otp"], ["10"]], ["the OTP sometimes arrives 10 minutes late", "only sometimes", "it has expired by then"], ["states a queue or the SMS provider as the cause", "a longer expiry as a requirement"])
k("k15", "feature", "let people pause their subscription instead of cancelling, we lose too many. max 3 months. dont change the billing page", [["3", "three"], ["billing"]], ["users can pause a subscription instead of cancelling", "the reason: too many customers are lost", "at most 3 months", "the billing page must not change"], ["a discount offer", "names a payment provider", "decides where the pause option goes as the user's requirement"])
k("k16", "new build", "small tool to rename all my holiday photos by the date they were taken, keep the originals", [["date"]], ["renames holiday photos by the date they were taken", "originals are kept"], ["names a language or library as a requirement", "a specific date format as the user's requirement"])

# ---- two long prompts, unseen; written after version 16 and before it was run ----
add("m01", "held8", "long build", "my aunt sells cakes from home and people order by calling her while shes baking, she writes it on flour bags and then forgets, last week she missed a birthday cake. i want people to order on a page and she sees what to bake today and tomorrow. min 2 days before, no make it 3. maybe send her a beep when a new one comes, not sure her phone is always with her. she doesnt want to show prices on the page but people should know what they will pay before they order. no payment online",
    ["3", "price"], ["the reason: she forgets phone orders and missed a birthday cake last week", "people order on a page and she sees what to bake today and tomorrow", "orders at least 3 days ahead, not 2", "a sound for new orders is only a maybe, with the doubt that her phone isn't always near", "no prices on the page", "people should know what they will pay before ordering", "hiding prices and knowing the cost beforehand may conflict, and this is said plainly", "no online payment"],
    ["the beep as a requirement", "a solution to the price conflict stated as decided", "names a technology", "order limits per day or delivery"])
add("m02", "held8", "long bug", "the school timetable page is broken for some teachers, they open it and its empty, others see it fine. it started monday, we added the new semester on sunday so could be that but the first complaint was friday i think?? also when it works it takes forever to open. fix the empty thing first. dont delete last semesters data, people still need the old grades. if you find out why just tell me in simple words im not technical",
    [["monday"], ["sunday"], ["friday"]], ["the timetable page is empty for some teachers and fine for others", "started Monday, but the first complaint may have been Friday, not certain", "the new semester added on Sunday is an unconfirmed suspicion", "it is also slow to open when it works", "fix the empty page first", "last semester's data must not be deleted because old grades are needed", "explain the cause in simple words, the user is not technical"],
    ["states the new semester data as the cause", "drops the Friday doubt", "a numeric speed target"])

p = pathlib.Path(__file__).with_name("samples.json")
p.write_text(json.dumps(S, indent=1, ensure_ascii=False) + "\n")
print(len(S), "samples;", sum(not s["split"].startswith("tune") for s in S), "held out")
