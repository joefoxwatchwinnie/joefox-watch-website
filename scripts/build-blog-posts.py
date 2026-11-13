# -*- coding: utf-8 -*-
"""重写博客文章：更详细 + 配图（工厂/质检/产品实拍）。"""
import json, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

F = '/uploads/factory/'


def fig(name, cap):
    return ('<figure><img src="%s%s.jpg" alt="%s" loading="lazy">'
            '<figcaption>%s</figcaption></figure>') % (F, name, cap, cap)


POSTS = [
    {
        'slug': 'why-buy-wholesale-watches-from-joefox-factory',
        'title': 'Why Buy Wholesale Watches From JOEFOX? Inside Our Guangzhou Factory',
        'excerpt': 'A straight answer to the question every new buyer asks: who are you, what do you actually make, and how do you control quality? Factory floor, QC gates, pricing logic and lead times — all in one place.',
        'image': F + 'real-lobby.jpg',
        'author': 'JOEFOX Team',
        'content': '\n\n'.join([
            '<p>If you are sourcing watches for the first time, you are probably talking to five or ten suppliers at once, and most of them sound identical: “we are a factory, we have 20 years of experience, our quality is the best”. This page is our attempt to be more useful than that. Below is what JOEFOX actually is, what we control with our own machines and hands, how quality is checked before goods leave, and how our prices are built.</p>',

            '<h2>1. What JOEFOX actually is</h2>',
            '<p>JOEFOX is a watch manufacturer based in Guangzhou, China. We are not a trading company that forwards your file to a third-party workshop: the assembly lines, the QC benches and the packing tables are ours, which is why we can quote a delivery date and hold to it.</p>',
            '<ul><li><strong>17 years</strong> in watch manufacturing, most of it for overseas importers, distributors and private-label brands.</li><li><strong>2,400 m²</strong> facility with dedicated assembly, testing and packing areas.</li><li><strong>80+ people</strong>, including a full-time QC team that reports separately from production.</li><li><strong>200,000+ pieces</strong> annual output across dual-movement, digital sports and quartz dress watches.</li></ul>',
            fig('real-assembly', 'Assembly bench — straps and cases are matched to the color sample before packing.'),
            '<p>Our default range is 70+ dual-movement models (analog + digital in one case) and 145+ quartz models, all of which you can see in the <a href="/products">online catalog</a> with real photos and tier prices. Everything in that catalog can be re-branded: dial logo, caseback engraving, color plating, packaging.</p>',

            '<h2>2. What we control in-house</h2>',
            '<p>“OEM capable” is easy to claim. Here is the specific list of processes we run ourselves versus what we buy in, because that difference decides your cost and your risk:</p>',
            '<table><tr><th>Process</th><th>In-house?</th><th>What it means for you</th></tr>'
            '<tr><td>Movement assembly &amp; regulation</td><td>Yes</td><td>We can swap Chinese quartz for Japanese quartz (typically +¥8/pc) and test each module before casing.</td></tr>'
            '<tr><td>Case polishing &amp; plating</td><td>Yes (IP / PVD)</td><td>Black, gold, rose gold and two-tone finishes are produced and color-matched in our own plating line.</td></tr>'
            '<tr><td>Dial printing &amp; logo application</td><td>Yes</td><td>Your logo goes on the dial and caseback without a separate print vendor, so a 100-piece run is realistic.</td></tr>'
            '<tr><td>Water resistance testing</td><td>Yes</td><td>3ATM / 5ATM test per batch, not per sample only.</td></tr>'
            '<tr><td>Case &amp; bracelet blanks</td><td>Mostly in-house, some specialised parts sourced</td><td>We tell you which parts are standard and which need tooling before you pay a deposit.</td></tr>'
            '<tr><td>Packaging</td><td>Standard boxes in-house, printed boxes via partner</td><td>You can ship in bulk polybags to save freight, or add branded boxes — priced separately.</td></tr></table>',

            '<h2>3. How quality is actually controlled</h2>',
            '<p>Quality is not a final inspection; it is five gates. If a batch fails a gate it stops there, which is why problems are usually caught while they are still cheap to fix.</p>',
            '<ol><li><strong>Incoming material check (IQC).</strong> Movements, hands, dials, cases and straps are sampled on arrival: dimensions, plating color against the approved standard, strap hardness and stitching.</li>'
            '<li><strong>In-process check (IPQC).</strong> During casing and assembly, the line checks hand alignment, dial dust, crown and pusher feel, and bezel rotation every 30–50 pieces.</li>'
            '<li><strong>Function test, 100% of units.</strong> Timekeeping accuracy, all pushers, alarm, backlight, date change, and a 3ATM pressure test. Units that fail are reworked or scrapped — not shipped.</li>'
            '<li><strong>Aging test.</strong> A sample from each batch runs 24–48 hours on a runner to catch intermittent movement faults that a 10-second check cannot find.</li>'
            '<li><strong>Final check (FQC) and packing.</strong> Case surface, crystal, strap, matching serial or model sticker, then packing against your approved carton mark.</li></ol>',
            fig('testing', 'Electrical and hand-alignment test — 100% of units pass before the caseback is closed.'),
            '<p>We photograph the QC record of your batch and can share it with the shipping documents. If you prefer a third-party inspection (SGS, BV, QIMA or your own agent), we welcome it — the goods are inspected at our facility before the balance payment, not after they are on the water.</p>',

            '<h2>4. Why our price looks lower than a trading company</h2>',
            '<p>Two reasons, and neither is “cheaper materials”. First, there is no middle layer: you are buying from the workshop that does the plating and assembly. Second, our prices are quoted as real FOB tiers instead of a single “discountable” number.</p>',
            '<p>A typical quote looks like this — the same watch, four quantity tiers, per piece, FOB Guangzhou/Shenzhen:</p>',
            '<table><tr><th>Quantity</th><th>What changes</th><th>Typical effect</th></tr>'
            '<tr><td>100 pcs</td><td>Setup, plating batch, packing run</td><td>Highest unit price</td></tr>'
            '<tr><td>300 pcs</td><td>Shared plating batch</td><td>≈3–5% lower</td></tr>'
            '<tr><td>500 pcs</td><td>Better material purchasing</td><td>≈6–10% lower</td></tr>'
            '<tr><td>1,000+ pcs</td><td>Dedicated line time</td><td>Lowest tier, quoted per model</td></tr></table>',
            '<p>On top of the metal price, <strong>plating is priced by the color of the steel band</strong>, because that is where the real cost sits:</p>',
            '<ul><li><strong>Silver steel and blue steel: no surcharge.</strong> They stay on the base price. A blue case with a silver bracelet is priced as silver — the color of the case does not add cost.</li>'
            '<li><strong>Black, gold, rose gold and two-tone steel: +¥8 to +¥10 per piece</strong>, depending on the model and the number of plating steps.</li>'
            '<li><strong>Silicone, PU and nylon strap models: one price for every color.</strong> Coloring a strap is a material choice, not an extra plating process, so there is no per-color surcharge on those models at all.</li></ul>',
            '<p>That is the whole pricing logic. It is printed on each product page, so you can compute a quote yourself before you email us.</p>',
            fig('real-dial-press', 'Dial pressing — printed dials are set in-house, which is why a 100-piece custom logo run is realistic.'),

            '<h2>5. What we do not do</h2>',
            '<ul><li>We do not copy branded watches or print third-party trademarks. OEM means <em>your</em> brand.</li>'
            '<li>We do not quote a lead time we cannot hold. If a plating color is out of capacity, we say so before the deposit.</li>'
            '<li>We do not invent certificates. If a document matters to your market, tell us which one and we will confirm whether we can provide it — in writing.</li></ul>',

            '<h2>6. How to verify us before you send money</h2>',
            '<ol><li><strong>Video call from the floor.</strong> Ask us to walk the line live and show the model you are quoted. We do this weekly for new buyers.</li>'
            '<li><strong>Order a sample first.</strong> Stock colors ship in 7–15 days. You keep the sample; the sample fee is deducted from your bulk order.</li>'
            '<li><strong>Start at MOQ.</strong> 100 pcs per color for most models (300 pcs for mixed-color runs). No one has to gamble on 5,000 pieces to test a supplier.</li>'
            '<li><strong>Use a trade assurance or LC term.</strong> We work with T/T 30% deposit + 70% before shipment, and accept inspection before the balance.</li></ol>',
            fig('real-workshop', 'Plating and finishing area — the step that decides whether gold matches the approved sample.'),

            '<h2>7. What happens after you order</h2>',
            '<table><tr><th>Step</th><th>What we do</th><th>Time</th></tr>'
            '<tr><td>1. Quotation</td><td>Tier price, plating surcharge, packing options, freight estimate</td><td>Within 24 hours</td></tr>'
            '<tr><td>2. Sample / approval</td><td>Stock sample, or custom dial + logo sample with photo approval</td><td>7–15 days (stock) · 20–30 days (custom)</td></tr>'
            '<tr><td>3. Deposit &amp; production</td><td>30% deposit, materials booked, line scheduled</td><td>20–30 days</td></tr>'
            '<tr><td>4. QC &amp; balance</td><td>100% function test, batch photos, third-party inspection welcome</td><td>2–3 days</td></tr>'
            '<tr><td>5. Shipment</td><td>FOB Guangzhou/Shenzhen, or EXW if you use your own forwarder</td><td>Per booking</td></tr></table>',

            '<h2>Questions buyers ask us most</h2>',
            '<p><strong>“Can I mix colors in one order?”</strong> Yes. Mixed-color runs start at 300 pcs; a single color starts at 100 pcs.</p>',
            '<p><strong>“Can you put my logo on the dial and the caseback?”</strong> Yes — dial printing, caseback engraving and crown logo are all done in-house. Send a vector file (AI/SVG/PDF).</p>',
            '<p><strong>“What if some pieces arrive faulty?”</strong> Tell us the quantity and send photos within the agreed after-sales window. We replace defective units in the next shipment or credit them, and we always include spare parts for common wear items on request.</p>',
            '<p><strong>“Do you ship small orders?”</strong> We ship LCL and air freight for trial orders; your forwarder or ours. Freight and duties are never included in the FOB price, so there are no surprises later.</p>',
            '<p>If you want to check a specific model, the fastest path is the <a href="/products">catalog</a> (real photos, colors, tier prices), then send the model numbers you like through WhatsApp. You will get a quote with the exact surcharges, not a range.</p>',
        ]),
    },
    {
        'slug': 'how-to-choose-a-watch-manufacturer',
        'title': 'How to Choose a Watch Manufacturer: A 12-Point Checklist for Importers',
        'excerpt': 'Most sourcing mistakes are decided in the first two weeks, before a single deposit is paid. Use this checklist to separate a real watch factory from a middleman — and to avoid the four failures importers hit most often.',
        'image': F + 'real-workshop.jpg',
        'author': 'JOEFOX Team',
        'content': '\n\n'.join([
            '<p>Choosing a watch manufacturer is not really a price comparison. Two suppliers can quote the same $4.20 and give you completely different outcomes: one ships on time with a matching plating color, the other sends a batch with 6% dead movements and a gold that does not match the sample. This checklist is what we would use ourselves if we were buying.</p>',

            '<h2>1. Are they a factory or a trading company?</h2>',
            '<p>Ask three specific questions: which processes happen in your building, how many people are on the assembly line, and can I see the plating line on a video call. A factory answers with details and hesitations about capacity. A trading company answers with adjectives.</p>',
            '<p>This matters because the middle layer is where your lead time and your quality complaint both disappear. If the plating is subcontracted twice, nobody owns the color match.</p>',

            '<h2>2. Does the catalog show real photos or rendered mockups?</h2>',
            '<p>Look at the small things: reflections on the crystal, dust on the strap in the corner of the frame, the shadow under the case. Real studio photos and 3D renders are easy to tell apart once you know to look. Ask for a phone photo of the exact model on a table — it takes them 30 seconds and tells you whether the watch physically exists.</p>',

            '<h2>3. What is the real MOQ — per color or per model?</h2>',
            '<p>“MOQ 100 pcs” usually means 100 per color, not 100 across five colors. Ask explicitly, and ask what happens with mixed-color orders: a factory with its own plating line can usually run 300 pcs split across three colors, while a trader will push you to 500 per color.</p>',

            '<h2>4. How is the price actually built?</h2>',
            '<p>A quote you can audit has four parts: base metal and movement, plating surcharge by color, packing, and freight term (FOB / EXW). If the supplier only gives you one number and says “we will discount for quantity”, you cannot compare offers — and you cannot see where they will cut corners later.</p>',
            '<blockquote>Rule of thumb: silver and blue steel plating are usually free; black, gold, rose gold and two-tone plating add roughly ¥8–10 per piece; silicone and PU strap models are normally one price for every color.</blockquote>',

            '<h2>5. Which movement, and can you upgrade it?</h2>',
            '<p>Chinese quartz is the default and is fine for volume gift and promotional programs. Japanese quartz (Miyota / Seiko) adds cost but improves accuracy and battery life. Ask for the upgrade price per piece in writing, and ask whether the case is designed for both — a case that only fits one module limits your future options.</p>',

            '<h2>6. How do they test water resistance?</h2>',
            '<p>“3ATM” on a spec sheet means nothing unless it is tested per batch. Ask: do you pressure-test every unit, or only a sample? A factory that tests 100% will say so immediately; one that does not will change the subject to the caseback gasket.</p>',

            '<h2>7. What does the QC report look like?</h2>',
            '<p>Ask to see a real QC sheet from a previous order — not a certificate, a working document. It should show what was checked, how many units, what the defect rate was, and who signed it. If they cannot produce one, the “strict quality control” on their website is marketing.</p>',
            fig('real-esd-test', 'Test bench: dials checked against the approved sample before assembly.'),

            '<h2>8. Can they show you a plating color match?</h2>',
            '<p>Gold and rose gold are the two colors where cheap factories lose control: batch A is warm, batch B is greenish. Ask for the approved plating sample to be kept and compared against production. Good factories keep a “golden sample” on the shelf with your order number.</p>',

            '<h2>9. What is the sample lead time versus production lead time?</h2>',
            '<p>Stock sample: days. Custom dial and logo sample: weeks. Bulk after approval: 20–30 days for most models. A supplier who quotes “15 days” for a custom 500-piece plating order is either guessing or planning to subcontract it.</p>',

            '<h2>10. Do they accept third-party inspection?</h2>',
            '<p>The answer tells you how confident they are. SGS, BV, QIMA or your own agent inspecting at the factory before the balance payment is normal practice — refusal is a red flag, not a negotiating tactic.</p>',

            '<h2>11. What is the after-sales mechanism, in writing?</h2>',
            '<p>Ask for: the warranty window on the movement, what counts as a defect, how replacements are shipped (with the next order or separately), and who pays freight on replacements. Get it in the proforma invoice or the order confirmation, not in a chat message.</p>',

            '<h2>12. Do they answer technical questions like a manufacturer?</h2>',
            '<p>Send one specific question: “what is the case thickness tolerance on this model” or “can the date wheel be printed in Arabic”. A factory replies with a number or a photo. A trader replies with “yes dear, no problem”.</p>',
            fig('real-warehouse', 'Finished cartons in our warehouse — ask for a photo with your model number before shipping.'),

            '<h2>The four failures we see most often</h2>',
            '<ol><li><strong>Color drift between sample and bulk.</strong> Caused by plating being subcontracted per batch. Fix: keep an approved sample and require a comparison photo before shipment.</li>'
            '<li><strong>Dead movements discovered by the end customer.</strong> Caused by skipping the 24–48 hour aging test. Fix: require a batch aging report.</li>'
            '<li><strong>“In stock” that is not in stock.</strong> Caused by the supplier buying from a wholesale market. Fix: ask for a photo of the cartons with your model number.</li>'
            '<li><strong>Freight surprises.</strong> Caused by quoting CIF without confirming the forwarder. Fix: insist on FOB, and get a freight quote separately.</li></ol>',

            '<h2>How this checklist maps to how we work</h2>',
            '<p>Every point above is something we publish or can show: real photos in the <a href="/products">catalog</a>, MOQ per color, tier pricing with the plating surcharge printed on the page, 100% function test plus a batch aging test, third-party inspection welcome, and a written after-sales window on the order confirmation.</p>',
            '<p>If a supplier you are evaluating scores badly on points 1, 4 and 7, the price difference you are chasing is probably the cost of the process they skipped.</p>',
        ]),
    },
    {
        'slug': 'analog-digital-dual-movement-watches-guide',
        'title': 'Analog-Digital Dual Movement Watches: The Complete Buyer\'s Guide',
        'excerpt': 'Dual-movement watches sell well because they look technical and price well. Here is how the two movements work together, what to check before ordering, and how to build a color range that actually sells.',
        'image': F + 'design.jpg',
        'author': 'JOEFOX Team',
        'content': '\n\n'.join([
            '<p>A dual-movement watch puts an analog movement and a digital module in the same case: hands for the main time display, an LCD for the second time zone, chronograph, alarm or date. For importers it is one of the easiest categories to sell, because it sits between “sporty” and “technical” and looks more expensive than it costs.</p>',

            '<h2>How the two movements share one case</h2>',
            '<p>Inside the case there is a quartz analog movement driving the hands, and a separate digital module with its own battery, LCD and pushers. They are independent: if the digital module dies, the hands keep running. That independence is also the main design constraint — the case has to hold two batteries and two sets of contacts, which is why the caseback gasket and the pusher seals matter more than on a simple analog watch.</p>',
            '<p>Good dual-movement construction has three traits: the digital module is screwed down rather than glued, the pushers have double O-rings, and the two batteries are separately accessible (or the module has a long-life cell). Ask your supplier which of these applies.</p>',

            '<h2>What the LCD can display</h2>',
            '<ul><li><strong>Dual time</strong> — a second time zone next to the analog time. The most popular configuration for travel retail.</li>'
            '<li><strong>Chronograph</strong> — 1/100 second or 1/1000 second stopwatch, usually with split time.</li>'
            '<li><strong>Alarm and hourly chime</strong> — cheap to add and popular in school and gift channels.</li>'
            '<li><strong>Date / day</strong> — often the reason a buyer picks dual-movement over analog: the digital window shows the date more legibly.</li>'
            '<li><strong>Backlight</strong> — EL or LED. EL is softer, LED is brighter and cheaper.</li></ul>',

            '<h2>What to check before you place an order</h2>',
            '<ol><li><strong>Hand alignment with the digital display.</strong> Set both to the same time and check at 12:00, 3:00, 6:00 and 9:00. A 2–3 minute offset is normal; 10 minutes means the module or the hand setting is sloppy.</li>'
            '<li><strong>Pusher feel.</strong> Every pusher should click cleanly, with no gritty travel and no dead zone. Pushers that feel soft are the first thing to leak.</li>'
            '<li><strong>LCD contrast at an angle.</strong> Cheap modules wash out when viewed from below. Look at the display from 45° down.</li>'
            '<li><strong>Water resistance claim.</strong> Dual-movement sports cases are usually 3ATM (daily splash) or 5ATM (swimming). Never accept “30m waterproof” as a marketing number — ask for the pressure test value per batch.</li>'
            '<li><strong>Weight and balance.</strong> A dual-movement case with a steel bracelet should feel dense but not top-heavy. If the case is heavy and the bracelet light, the watch rotates on the wrist and returns as a complaint.</li></ol>',
            fig('testing', 'Hand position and digital time are checked against each other on every unit.'),

            '<h2>Building a color range that sells</h2>',
            '<p>The mistake new buyers make is ordering 10 colors evenly. In practice, dual-movement watches sell in a predictable pattern:</p>',
            '<ul><li><strong>Silver steel</strong> — the volume base. Roughly 35–45% of a typical order, and it carries no plating surcharge.</li>'
            '<li><strong>Black steel</strong> — the second best seller, especially in sport and youth channels. Black IP plating is a small surcharge.</li>'
            '<li><strong>Blue</strong> — growing fast, and often priced like silver when the case is blue with a silver bracelet.</li>'
            '<li><strong>Gold and rose gold</strong> — lower volume, higher perceived value; good for gift and retail display, small surcharge.</li>'
            '<li><strong>Two-tone</strong> — the “looks expensive” option used in retail windows; usually the smallest run.</li></ul>',
            '<p>A practical first order for a new market: 40% silver, 25% black, 20% blue, 10% gold, 5% two-tone. Once you know which color turns, reorder that color at the higher tier and use the lower tier for the slow ones.</p>',

            '<h2>Pricing: what actually changes the cost</h2>',
            '<p>Two things move the price of a dual-movement watch: the movement upgrade (Chinese quartz to Japanese quartz, typically +¥8/pc) and the plating color of the steel band. Silver and blue steel stay on the base price; black, gold, rose gold and two-tone add roughly ¥8–10 per piece. Models with silicone, PU or nylon straps are one price across all colors, because the color is in the strap material rather than a plating step.</p>',
            '<p>Quantity tiers do the rest: 100 / 300 / 500 / 1,000+ pcs, with the biggest drop usually between 300 and 500.</p>',

            '<h2>Customization that is worth doing</h2>',
            '<ul><li><strong>Dial logo and caseback engraving</strong> — highest perceived value per yuan spent. Vector file, one-time setup.</li>'
            '<li><strong>Custom dial color or texture</strong> — worth it above 300 pcs, where the print setup is amortised.</li>'
            '<li><strong>Bezel or pusher accent color</strong> — a cheap way to make a standard model look like your own line.</li>'
            '<li><strong>Branded box</strong> — matters in retail, irrelevant in marketplace bulk. Price it separately and decide.</li>'
            '<li><strong>Custom strap</strong> — possible for silicone and PU above 500 pcs; skip it for your first order.</li></ul>',

            '<h2>Common returns and how to avoid them</h2>',
            '<table><tr><th>Complaint</th><th>Root cause</th><th>Prevention</th></tr>'
            '<tr><td>“Digital display stopped”</td><td>Module not screwed down, moisture ingress</td><td>Require screwed modules and a per-batch 3ATM test</td></tr>'
            '<tr><td>“Hands do not match the LCD”</td><td>Hands set without a reference</td><td>Require the 4-position hand alignment check</td></tr>'
            '<tr><td>“Plating wore off at the buckle”</td><td>Thin IP layer on a high-friction area</td><td>Specify plating thickness and test the clasp area</td></tr>'
            '<tr><td>“Battery dead on arrival”</td><td>Old stock cells</td><td>Ask for the cell production date and a pull-tab packing standard</td></tr></table>',
            '<p>All 70+ dual-movement models are in our <a href="/products?series=dual-movement">catalog</a> with real color photos, per-color surcharges and tier pricing. If you want a recommendation for your market, send us the channel (retail, marketplace, gift, school) and target retail price and we will shortlist five models.</p>',
        ]),
    },
    {
        'slug': 'oem-watch-moq-and-lead-time-explained',
        'title': 'OEM Watch MOQ, Lead Time and Plating Surcharges — Explained Without the Fog',
        'excerpt': 'Why is MOQ 100 pcs for one color but 300 for three? Why does the same watch cost more in gold? What actually happens in the 20–30 days of production? A plain-language breakdown of the numbers on our quotes.',
        'image': F + 'real-warehouse.jpg',
        'author': 'JOEFOX Team',
        'content': '\n\n'.join([
            '<p>Most first-time buyers get a quote with four numbers (MOQ, unit price, sample lead time, production lead time) and no explanation of how they connect. This article breaks the four apart, using our own numbers, so you can plan cash flow and launch dates without guessing.</p>',

            '<h2>MOQ: 100 pcs, but per color</h2>',
            '<p>Our standard MOQ is <strong>100 pcs per color</strong> for stock models, and <strong>300 pcs for a mixed-color run</strong>. That sounds arbitrary until you see the production sequence:</p>',
            '<ul><li>Plating is done in batches. A batch has a minimum tank load — below roughly 300 pieces, the tank time is the same as for 1,000.</li>'
            '<li>Dial printing has a one-time setup (screen or pad). It is amortised across the run, so small runs carry the setup entirely.</li>'
            '<li>Packing and carton marking are per order, not per piece — 100 pcs is already a full packing job.</li></ul>',
            '<p>So the MOQ is not a sales rule, it is the point where the fixed costs stop dominating the unit price. Above 300 pcs the numbers start to move: 300 to 500 is usually the biggest drop, and 1,000+ is quoted per model because it gets dedicated line time.</p>',

            '<h2>Why the same watch costs more in gold</h2>',
            '<p>Plating is the second-largest cost after the case and movement, and it is priced by the color of the <strong>steel band</strong> — the largest plated surface on the watch:</p>',
            '<table><tr><th>Band color</th><th>Surcharge</th><th>Why</th></tr>'
            '<tr><td>Silver (natural steel)</td><td>0</td><td>Polished or brushed stainless, no plating step</td></tr>'
            '<tr><td>Blue</td><td>0</td><td>We price a blue case the same as silver — the case color is not the cost driver</td></tr>'
            '<tr><td>Black</td><td>+¥8–10</td><td>Black IP is a multi-layer process with high reject rates</td></tr>'
            '<tr><td>Gold</td><td>+¥8–10</td><td>Gold IP needs a thicker layer plus a top coat to hold the tone</td></tr>'
            '<tr><td>Rose gold</td><td>+¥8–10</td><td>Same as gold, with tighter color tolerance</td></tr>'
            '<tr><td>Two-tone</td><td>+¥8–10</td><td>Two masking steps: plate the gold, mask it, finish the steel</td></tr></table>',
            '<p>Models with <strong>silicone, PU or nylon straps are one price for every color</strong>. There is no plating step to add — the color comes from the strap material, so black, red, green or orange cost the same per piece.</p>',
            '<p>The surcharge is per piece, applies to every quantity tier equally, and is printed on each product page so you never have to ask for it twice.</p>',
            fig('real-dial-press', 'Dial pressing and case fitting — the two steps that set the production calendar.'),

            '<h2>Sample lead time: 7–15 days stock, 20–30 days custom</h2>',
            '<p>Two different processes get called “sample”:</p>',
            '<ul><li><strong>Stock sample</strong> — we pull a finished piece from the line in an existing color, add your logo only if the dial tooling allows, and ship. 7–15 days including booking.</li>'
            '<li><strong>Custom sample</strong> — new dial color, new print, new plating color, or a new caseback engraving. Materials are booked, the plating tank is scheduled, and the sample is assembled on a sample bench. 20–30 days is realistic.</li></ul>',
            '<p>Ask which one you are buying. A “sample in 10 days” quote for a custom rose-gold dial usually means they will send you a similar stock piece and call it a sample.</p>',
            '<p>Sample fees are charged and then deducted from the bulk order. That is deliberate: it keeps both sides honest about whether the project is real.</p>',

            '<h2>Production lead time: what happens in those 20–30 days</h2>',
            '<table><tr><th>Stage</th><th>Days</th><th>Notes</th></tr>'
            '<tr><td>Material booking</td><td>3–5</td><td>Cases, movements, hands; plating color scheduled</td></tr>'
            '<tr><td>Plating &amp; case finishing</td><td>5–8</td><td>The bottleneck for gold / black / two-tone</td></tr>'
            '<tr><td>Dial printing &amp; logo</td><td>3–4</td><td>Runs parallel to plating</td></tr>'
            '<tr><td>Assembly</td><td>4–6</td><td>Hand setting, module, casing, gasket</td></tr>'
            '<tr><td>Function test &amp; aging</td><td>2–3</td><td>100% test plus 24–48 h batch aging</td></tr>'
            '<tr><td>Final QC &amp; packing</td><td>2–3</td><td>Photos sent before balance</td></tr></table>',
            '<p>Add freight booking time on top: sea LCL to Europe or the US is typically 30–45 days door to door, air is 5–10 days. Plan your launch from the ship date, not the order date.</p>',
            fig('real-assembly', 'Production is scheduled by plating batch — that is why color choice affects the calendar, not only the price.'),

            '<h2>Payment and inspection</h2>',
            '<p>Standard terms are 30% deposit with the order and 70% before shipment, after your inspection or ours. We accept third-party inspection at the factory before the balance — SGS, BV, QIMA or your own agent. Freight and import duties are never included in the FOB price.</p>',

            '<h2>Ways to reduce the first order without hurting the launch</h2>',
            '<ol><li><strong>Order silver and blue first.</strong> No plating surcharge, and they are the highest-volume colors in most markets.</li>'
            '<li><strong>Use one dial print for several colors.</strong> The print setup is paid once.</li>'
            '<li><strong>Ship in polybags with one branded display box.</strong> Branded packaging can be added on the second order once you know the model sells.</li>'
            '<li><strong>Mix colors to reach 300 pcs</strong> instead of ordering 100 pcs of three models — one plating batch, one packing job, better unit price.</li>'
            '<li><strong>Skip custom tooling on order one.</strong> Logo printing and caseback engraving get you 80% of the branding value at 5% of the cost.</li></ol>',

            '<p>Every model in the <a href="/products">catalog</a> lists its tier prices, its colors, and the surcharge per color, so you can build the whole calculation before contacting us. When you are ready, send the model numbers, quantities and colors — you will get a proforma invoice with the exact numbers, not a range.</p>',
        ]),
    },
]


def main():
    db = json.load(open('data/db.json'))
    now = datetime.datetime.now().isoformat(timespec='seconds')
    existing = {p['slug']: p for p in db.get('posts', [])}
    out = []
    for i, p in enumerate(POSTS):
        old = existing.get(p['slug'], {})
        out.append({
            'id': old.get('id', 'post-%d' % (i + 1)),
            'slug': p['slug'],
            'title': p['title'],
            'excerpt': p['excerpt'],
            'content': p['content'],
            'image': p['image'],
            'author': p['author'],
            'created_at': old.get('created_at', now),
            'updated_at': now,
            'active': True,
        })
    db['posts'] = out
    json.dump(db, open('data/db.json', 'w'), ensure_ascii=False, indent=1)
    print('文章:', len(out))
    for p in out:
        print('  %-55s %5d 字符, 图 %d 张' % (p['slug'], len(p['content']), p['content'].count('<figure>')))


if __name__ == '__main__':
    main()
