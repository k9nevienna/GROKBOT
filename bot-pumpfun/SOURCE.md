# Source record

User-supplied post (claims, not independently verified):

> still don't understand why everyone isn't doing this yet.
>
> $100 in. $9,650 out. Grok Bot did all of it in 24 hours
>
> it works like a sorting machine. every new pumpfun coin goes through 4 checks in a row:
>
> 01 → mint revoked, liquidity burned
> 02 → no bundles, no snipers
> 03 → at least 3 smart wallets inside
> 04 → real volume in the last 5 minutes
>
> fail one, straight to the trash. 7 agents run it in parallel, around the clock
>
> 9 made it to a buy. top 0.7%
>
> check 1 trashed 662
> check 2 trashed 359
> check 3 trashed 201
> check 4 trashed 134
> the 7 agents:
>
> 01 / SCOUT
> catches every new pumpfun launch
> github.com/swcstudiospace…
>
> 02 / RUG
> mint, freeze, LP, honeypot. trashed half the feed alone
> github.com/swcstudiospace…
>
> 03 / BUNDLE
> bundles, snipers, dev wallet. too crowded = trash
> github.com/swcstudiospace…
>
> 04 / WHALES
> no buy without 3+ smart wallets already in
> github.com/swcstudiospace…
>
> 05 / HEAT
> real volume in the last 5 minutes or no buy
> github.com/swcstudiospace…
>
> 06 / CHIEF
> 4 GO = buy. anything else = trash
> github.com/swcstudiospace…
>
> 07 / EXIT
> watches every open position. liquidity slides, it's out
> github.com/swcstudiospace…
>
> what it taught me:
> → your edge isn't what you buy. it's what you throw away
> → 8 red trades are fine. one full rug isn't
> → the trash can is the most profitable part of the bot

Screenshot transcription: Grok Bot Flow tide-scan-24h; 1,050 scanned, 8 buy, 519/282/158/105 killed in four gates (these counters do not reconcile if interpreted as mutually exclusive); sniper threshold displayed under 20%; three smart wallets; volume 3x over five minutes; Jupiter quote/sign/send/landed diagram; LP exit guard; SL -10%; wallet $3,553.67 from $100, separate from the post's $9,650; 29 trades / 79% win shown in positions panel. Screenshot is a visual claim, not a transaction ledger. Image bytes are not archived here.

Seven links recovered from https://xitter.cf/itsbramo/status/2126020726868111397, a related post by the same author:
1. https://github.com/swcstudiospace/PumpGrok/blob/main/agents/scout.md
2. https://github.com/swcstudiospace/PumpGrok/blob/main/agents/rug.md
3. https://github.com/swcstudiospace/PumpGrok/blob/main/skills/holder-and-flow-analysis/SKILL.md
4. https://github.com/swcstudiospace/PumpGrok/blob/main/agents/whale.md
5. https://github.com/swcstudiospace/PumpGrok/blob/main/skills/momentum-signals/SKILL.md
6. https://github.com/swcstudiospace/PumpGrok/blob/main/agents/chief.md
7. https://github.com/swcstudiospace/PumpGrok/blob/main/agents/exit.md

The current RUG agent monitors post-entry; actual entry authority is agents/risk.md, also archived. The thresholds from the related posts are hypotheses, not a demonstrated edge. No verified transaction IDs or complete trading history supplied.
