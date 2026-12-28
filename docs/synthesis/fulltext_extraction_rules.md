# Full text screening and extraction rules

Version **0.3.2**, 2026-11-30. Every extracted file records the version it
was made under (`rules_version`). A change to these rules is a new version,
listed at the end, so any extraction can be traced to the rules it used.

One pass per paper: decide whether the paper stays in, and if it does,
extract every value it reports for the review's three outcomes, each with
the exact words it came from.

## 1. What you are given

- The PDF, `outputs/04_fulltext/pdf/<record_id>.pdf`. Read it as page images
  and text, so tables and figures are read as they print.
- The record: title, the practices it was tagged with (`practice:` tags in
  Zotero, `practices` in `included_records.csv`), and its outcome folder.
- The defined practices: `catalogues/vocab_practices.csv` (definition and
  what does not count).

## 2. Full text screening

The paper stays in when all four hold. Otherwise record `exclude` and the
first criterion it fails, and extract nothing.

| Criterion | Exclude reason |
|---|---|
| The study is in Africa (at least one site or survey area) | `not_africa` |
| It studies one of the defined practices as an intervention, as defined in the vocabulary, not one it only mentions | `no_defined_practice` |
| It reports at least one value for an outcome below: costs or returns, adoption, or carbon income | `no_outcome_data` |
| The values are its own (field, survey, project or model results), not only figures quoted from other studies | `only_secondary` |

A paper whose only defined practices are `not_taken_forward` or `out_of_scope`
in the vocabulary (for example only `nutrient_mgmt_b`, dropped in practice
register v0.2) is `exclude`, reason `practice_out_of_scope`.

A review or meta-analysis is `exclude`, reason `review`, unless it reports
its own pooled numbers for Africa; then it stays in and those numbers are
extracted with `data_type = secondary`.

Two further reasons: `pdf_problem` when the saved PDF is missing,
unreadable or not the paper in the record (an EGUsphere comment saved as
the preprint), and `duplicate` when the paper reports the same study and
tables as a record already extracted, which keeps the rows; `notes` names
that record. Practices that are `not_taken_forward`
or `out_of_scope` in the vocabulary are recorded but do not by themselves keep
a paper in.

## 3. What to extract

One row per value, in one of three tables. Extract every relevant value in
the paper, including each treatment, season, site and year separately. Never
average, pool or pick a "best" one, and never calculate a value the paper
does not print.

Where the same value is printed more than once, take it from a table first,
then a figure, and from the text only when it is in neither (text is where
papers most often misquote their own tables). When they differ, record the
other value in `note`.

### cost_return (the 2022 World Bank template)

One row per economic outcome per treatment against its control, only for
comparisons the paper itself makes. Never build a comparison from two columns
the paper does not compare.

**What the row is about**

| Column | What |
|---|---|
| `outcome` | Exactly one name from the outcome list (section 6), chosen by what was calculated (which costs were subtracted from what), not by the paper's label. Plain names, with the area or animal in the unit: `Variable Cost`, unit `KES/ha` |
| `label_in_paper` | The paper's own name for the measure, as printed ("net benefit", "bénéfice brut") |
| `outcome_formula` | For ratios, `Other (named)` and any outcome whose content is not obvious: the formula as the paper states it ("gross return / total cost"), or `unstated` |
| `outcome_unit` | The paper's unit, currency as an ISO 4217 code (`KES/ha`, `USD/farm`, `XOF/ha`). F CFA is `XOF` in West Africa and `XAF` in Central Africa; Ghana's cedi before 2007 is `GHC`, after is `GHS`; the Tunisian dinar is `TND`. When a value is printed in two currencies, take the USD one |
| `is_incremental` | `yes` when the paper prints only the difference from its control (incremental net benefit, incremental NPV); then `value_con` is empty and `control_name` names the baseline. Otherwise `no` |
| `exchange_rate` | The paper's rate, as printed, with its year if given ("1 USD = 2.402 GHS"). Never convert during extraction |

**The treatment and its control**

| Column | What |
|---|---|
| `practice` | Vocabulary code of the practice the row is about |
| practice columns (`awd`, `biochar`, `rotational_grazing`, `ca_bundle`, `cover_crops`, `nutrient_mgmt_b`, `trees_in_farmlands`, `fodder_banks`, `feed_mgmt`, `silvopasture`, `dsr`, `sri`, `erw`, `boundary_plantings`, `improved_fallow`, `riparian_buffers`, `shaded_perennials`, `crop_livestock_integration`, `solar_irrigation`, `water_harvesting`, `improved_varieties`) | For each vocabulary practice the treatment has **and its control does not**: its sub-practice, from the `subpractices` column of `catalogues/vocab_practices.csv` (`nutrient_mgmt_b = isfm`, `ca_bundle = no_till_residue`), several joined by `; `; `unspecified` when the paper does not say which; `yes` for a practice with no sub-practices. Otherwise empty. A practice in both arms is not part of the contrast and is not marked. Biochar: `with_fertiliser` whenever the treatment's biochar goes on with fertiliser (whether the control gets that fertiliser shows in `other_practices`); `blend` for biochar-compost and biochar-based fertilisers. Feed management (register G1.1): `supplementation` only when the supplement is grown on the farm (fodder legumes, fodder trees); bought-in concentrates as the main lever are `supplementation_bought_in` (extracted, not pooled). Shaded perennials: the crop under the shade trees, `coffee`, `cocoa` or `tea` |
| `feedstock` | Biochar rows only: what the char was made from, one of `crop_residue`, `manure`, `forest_residue` (wood or sawdust from forest or woodland), `wood_unspecified`, `other`, `unstated`. Practice register C2.3 excludes forest-residue feedstock: those rows are still extracted, and `forest_residue` is the flag. Empty for other rows |
| `other_practices` | Anything else the treatment has and the control does not (mineral fertiliser, compost, irrigation, a variety not in the vocabulary), named as in the paper, always, even when it is part of an integrated package such as ISFM (compost + NPK against no fertiliser lists the NPK here). Not listed: inputs that are part of how the practice itself works (herbicide replacing tillage in no-till); their cost goes in the cost columns, as in 2022. More than one entry across the practice columns and `other_practices` means the row is a bundle |
| `common_practices` | What both arms share that is not part of the contrast, so rows of a factorial trial can be told apart: the other factors (fertiliser regime with its dose, cropping system, rotation, the fallow before the crop), or the basal diet of a feeding trial. Named as in the paper, several joined by `; `. Never a bundle signal and never marked in a practice column. Empty when the arms share nothing worth naming |
| `comparator_matches_vocab` | `yes` when the control is the vocabulary's comparator for `practice` (`catalogues/vocab_practices.csv`, column `comparator`), `no` when it is not (a no-fertiliser control for `nutrient_mgmt_b`), `unclear` |
| `product`, `product_con` | Crop or animal product of the treatment and of the control (sole maize against a maize-bean intercrop) |
| `treatment_name`, `control_name` | As the paper names them, dose included ("Biochar 10 t/ha + 45 kg N/ha"). No control in the paper: `control_name` is `no control` (so we know it was looked for) |
| `replicates` | Replicates for trials, sample size for surveys, empty for models |
| `animals_per_rep` | Animals per replicate, for livestock |
| `country`, `site` | ISO3 country, site as printed |

Skip a treatment whose only contrast with its control is a practice that is
`not_taken_forward` or `out_of_scope` (a living fence, sole jatropha).

**The values**

| Column | What |
|---|---|
| `value_trt`, `value_con` | The number, cleaned: a dot for decimals and no thousands separators. "2.788" meaning 2,788 is `2788`, and the reading goes in `note` |
| `value_trt_error`, `value_con_error`, `error_type` | Spread and its type: `SD`, `SE`, `SEM`, `SED`, `LSD`, `CI95`. One value printed for a whole column is written on every row, type prefixed `Grouped` (`Grouped LSD`), as in 2022 |
| `measurement_year` | `2019` for a year; `2019.1`, `2019.2` for the first and second season starting in 2019 (season name in `note`); `2019..2020` for a value aggregated (averaged or summed) over 2019 and 2020, saying which in `note`; `2019.1..2019.2` for two seasons aggregated. A season spanning two calendar years takes its start year. A model year with no calendar year is `Y1`, `Y2`… No year in the paper: empty, said in `note`, never the publication year |
| `scenario` | The base case's name when a paper names it ("baseline", "0-Actual", "current prices"). Values of alternative scenarios are not extracted (person QC, 24 Dec 2026). Discount rates go in `discount_rate`, not here |
| `discount_rate`, `discount_period` | For NPV, IRR and other discounted outcomes |

Every season and year is a row of its own, including each year of a cash
flow table. An average or a total over years or seasons is taken only when
the paper does not print the values it is built from.

Factorial trials whose economics the paper does not pair: every treatment
against the paper's own control (the zero or unfertilised plot), as in
records 6135671 and 6135863.

Supplementary material: when the paper says values in scope are in
supplementary material that is not in the PDF, record it in the paper's
`supplementary` field: `cited_not_found`, or `cited_found` with its URL if a
free copy exists. Values from it are extracted once a person has saved it as
`outputs/04_fulltext/pdf/<record_id>_supp.pdf`.

**Which costs are included** (2022 columns)

| Column | What |
|---|---|
| `budget_type` | `partial` (only the costs that vary between treatment and control), `full`, `unstated` |
| `labour_valued` | Family labour given a money value: `yes`, `no`, `unstated` |
| `costs_unknown` | `Yes` when the paper does not say which costs it counted; the item columns are then empty |
| `seeds`, `nutrient_inputs`, `labour`, `pest_control_inputs`, `land_rent`, `equipment_costs`, `tax`, `transport`, `irrigation`, `feed`, `interest` | `Yes` counted; `No` the item is used but not counted (or the paper lists its costs and this is not among them); `NA` the item does not apply to this system (irrigation in a rainfed trial) |
| `input_production` | For an input made on or off the farm (biochar, compost, feed blocks): `Yes` the cost of making it is counted, `No` the input is used but making it is not costed, `NA` no made input |
| `other_costs` | Any other counted item, by name (marketing, power, certification, water fees) |

Fill these for returns, margins and ratios as well as costs: they record
what was subtracted.

**Checking**

| Column | What |
|---|---|
| `flag` | For a person to look at: `paper_inconsistent` (the paper's own numbers disagree, such as 18.67 against 186.7; keep the printed value), `table_image` (see section 4), `forage_not_fed` (forage grown and valued but never fed to animals: observational rows, no control), `integrity_concern` (signs the paper may not be genuine, such as accepted before received or values repeated across unrelated quantities; the rows are kept so the paper can be filtered out). Several flags are joined with "; " |

Marginal rates of return: extracted only when the paper says which
treatment each rate is against; never work the pairing out from the table.
A treatment the paper marks dominated ("D") gets no value and `dominated` in
`note`; a rate printed for the control itself is skipped. Ranges ("NPV from −17,940 to 0") are not extracted, as in 2022;
mention them in the paper's `notes`.

**Settled at the check of batches 1 and 2 (Namita, 27 Nov 2026)**

- *Animal fattening.* A fattening paper's "gross return" is the selling
  price minus the purchase price of the animal (the value of the weight
  gained). Code it `Gross Return` and write that in `outcome_formula`; when
  the paper does not say whether the purchase price is netted out, write
  `unstated` and what the paper does say. A selling price alone is
  `Other (named)`.
- *Before and after changes.* A change in the same arm from before to after
  the treatment (milk value before and after supplementation) is
  `Other (named)`, with the formula; it is neither a `Gross Return` nor
  `is_incremental` (that is a difference from the control).
- *Valued but not paid.* Values that are not cash to the farmer, such as
  nitrogen in a cover crop priced as urea (fertiliser replacement value) or
  an environmental benefit valued by willingness to pay, are extracted as
  `Other (named)`, with the formula, so they are never pooled with returns.
- *Discounted cash flows.* When a paper prints a yearly cash flow both
  undiscounted and discounted, take the undiscounted years and the totals
  (NPV, IRR, payback); not the discounted years, which are the same numbers
  times a discount factor.
- *Bought-in feed.* A commercial compounded concentrate is
  `supplementation_bought_in`, also when the control is a homemade
  concentrate.
- *A paper whose only money value is not a cost or return of the practice*
  (the replacement cost of nutrients lost to erosion) is `no_outcome_data`.
- *A harvested legume grown in a crop* (vetch under-sown in sorghum and cut
  for hay) is neither `cover_crops` nor `feed_mgmt`: `no_defined_practice`.
- *Carbon values built from borrowed sequestration rates times an assumed
  price*, with no with/without comparison of returns, are not the paper's own
  outcome data: `no_outcome_data`.
- *Unitless indices.* A ratio such as an acceptability index (treatment
  benefit over control benefit) has the unit `ratio`, never a currency.
- *Typeset tables.* A table whose numbers are in the PDF's text layer is
  `table`, even in a scanned-looking thesis; `table_image` only when the
  numbers are not in the text.
- *Biochar production only.* A paper on making biochar (a kiln) that never
  applies it to a field is `no_defined_practice`.
- *Crop residue treatment* (urea-treated straw) stays in `feed_mgmt`
  (`residue_treatment`) until the practice register decides on it.

**Settled at the second check of batch 1 (Namita, 30 Nov 2026)**

- *Be specific about the practice.* Read the design, not only the
  treatment names. The practice columns hold the vocabulary sub-practice
  that makes the treatment differ from its control; `other_practices` names
  every other component the treatment adds, with what it is made of and its
  dose ("compost: cow dung-based compost, biochar added during composting");
  `common_practices` names what both arms share. Two rows with different
  treatments should not read the same across these three.
- *Factorial trials.* The vocabulary practice is the contrast; every other
  factor is held the same in both arms and goes in `common_practices`.
  Tillage x cropping system (W2562627895): each tillage against
  conventional tillage within the same cropping system, the cropping system
  in `common_practices`. Tillage x fertiliser (W2979705580): no-till with
  residue against conventional tillage at the same fertiliser regime, the
  regime and the rotation in `common_practices`. Fertiliser is never the
  practice. Zero or minimum tillage with no residue retained, or none
  stated, is `ca_bundle = no_till` or `min_till` (strip tillage is
  `min_till`), never `unspecified`; these are a partial bundle, extracted
  but not pooled. Residue baled or removed is not retained. Fewer passes of
  the plough over the whole field (ploughing twice against four times) is
  conventional tillage in both arms: not extracted. A different full
  tillage (flat tillage by hoe with residues buried, against ridging) is
  practice `other`, with the tillage named in `other_practices`.
- *Dates on every row.* When a value is not printed with its own year or
  season, `measurement_year` (adoption: `year`) is the study period the
  methods give: the trial seasons (`2000.1..2001.1`), the months of a
  feeding trial (`2019`), the year the survey data were collected, the year
  of the prices a model uses. `note` says it is the study period and gives
  the page. Empty only when the paper gives no period at all, said in
  `note`; never the publication year.
- *Zero grazing* is a housing system, not a `feed_mgmt` practice: not
  extracted.
- *Cover crop species* go in the row's `note` when rows differ only by
  species.
- *Labour.* Only a printed total labour requirement (all operations) is
  taken. Labour by operation (land preparation, planting, weeding) is not
  extracted, and is not summed when the paper prints no total.

**Settled at the check of batch 3 (Namita, 2 Dec 2026)**

- *Homegardens* are not `trees_in_farmlands`. A paper whose agroforestry
  is mainly homegardens is `exclude`, reason `no_defined_practice`
  (W3141061450).
- *Micro-livestock* (grasscutters, rabbits) are not `feed_mgmt`. A paper
  on feeding them is `exclude`, reason `no_defined_practice` (W2412611211,
  W2995060891).
- *Gross Return rows* carry the cost items of the paper's budget (the
  `Yes`, `No` and `NA` of its cost or margin rows for the same treatment),
  not all `No`, so a gross return can be paired with the costs it was set
  against.
- *Ratios coded by what was calculated.* When the printed ratio matches a
  different cost base from the paper's own formula, the outcome code follows
  the numbers (VCR printed as gross return over total cost is
  `Benefit Cost Ratio (GRTC)`), the formula stays as the paper gives it, and
  `note` records the mismatch (W4411620212).

**Settled at the check of batch 4 (Namita, 2 Dec 2026)**

- *Crops under a timber plantation* (ginger under teak) are forestry, not
  `trees_in_farmlands`: `exclude`, `no_defined_practice` (W2150748701).
- *Trees budgeted as a fallow* (years with no crop before the crop returns)
  are `improved_fallow`, even when the paper calls them an intercrop:
  `practice_out_of_scope` (W2076465544).
- *Silage against hay* is a `feed_mgmt` contrast and is kept (W3133961717).
- *A vocabulary practice inside a bundle led by an out-of-scope practice*
  (conservation agriculture with a solar pump and drip) is kept as a bundle
  (W4388760770).
- *Observational values with no control* (per-plantation costs and returns
  across shade levels) are kept, control `no control`, comparator `unclear`
  (W1970296682). Thinning shade trees counts as dis-adoption.
- *Carbon-credit value that no one was paid* is not extracted: it is a
  scenario (person QC, 24 Dec 2026; it was `Other (named)` before). *A biochar producer's own returns* are biochar production only:
  not extracted (W3080935803).
- *The sale price of an animal alone* is not extracted (W2080141225).

**Settled at the check of batch 5 (Namita, 2 Dec 2026)**

- *Changing the share of one feed inside two complete feedlot rations* is
  not a `feed_mgmt` contrast: `exclude`, `no_defined_practice`
  (W4412499928).
- *A scenario led by a breed change* ("Holstein cows fed according to
  their potential") is not extracted, even when feeding changes with it
  (W1820609732).
- *A dual-purpose legume grown to leave its residue*, its grain not in the
  budget, is `cover_crops` (W4411290419).
- *Values at social (shadow) prices* are `Other (named)`, not returns
  (W2085797337). *Net benefits that count a value for crop residues* stay
  `Gross Margin` and `Benefit Cost Ratio`, with the residue value said in
  `note` (W2938956934).
- *A single cost line* (feed cost only) is coded `Variable Cost`, and
  `other_costs` names the one line it holds, so it is not mistaken for the
  total (W1820609732).
- *Figure values that differ from the numbers printed in the text* are
  read as plotted and flagged `paper_inconsistent` (W4393258957).

**Settled at the check of batch 6 (Namita, 2 Dec 2026)**

- *Forage grown in plots and valued at a hay price but never fed* is kept
  as observational `planted_forage` rows (control `no control`), flagged
  `forage_not_fed` (W7163375985, W4396958505).
- *Banana as the shade in coffee*, and taro or elephant grass cut for mulch
  between rows as `cover_crops`, are kept (W7203790749).
- *Balanced bought-in concentrates against the farmer's own concentrate
  ration* stay `supplementation_bought_in` (W4225949786).
- *A pig diet of sweet potato vine and fruit* is not a `feed_mgmt`
  sub-practice: `exclude`, `no_defined_practice` (W2612182865).
- *A trial where every plot is the practice and the only contrast between
  its variants is a change of season* (no-till without residue in season A,
  no-till on mulch in season B) has no comparison of the practice: the
  paper is excluded, `no_defined_practice`, not kept as observational rows
  (W4392387046, 3 Dec 2026).
- *A margin built on a before/after change in milk value* is
  `Other (named)`, not `Gross Margin` (W3030168291).
- *Running totals over years* (two-year or 34-month balances) are not
  taken when the yearly values are printed (W7203790749).
- *Supplement feed cost* in a fattening budget is a single cost line:
  `Variable Cost`, `other_costs` naming it (W2615085567).
- `other_practices` never repeats the coded practice itself (W4386916544).

**Settled at the check of batch 7 (Namita, 3 Dec 2026)**

- *Shallower whole-field ploughing that the paper calls minimum tillage*
  (10 or 20 cm against 30 cm ploughing) is `ca_bundle` `min_till`
  against the deepest ploughing (W4389389553).
- *A herbicide burndown followed by shallow tillage* is `min_till`, the
  herbicide named in `other_practices` (W4413446458).
- *Forage mixtures compared with the sole forage* (a legume added to a
  planted grass, never fed): `exclude`, `no_defined_practice`
  (W7166645923).
- *Wood ash and lime* with biochar are other practices, not fertiliser:
  the biochar stays `biochar_alone` (W7129779241).
- *Price-sensitivity scenarios* the paper prints for one treatment are
  kept, `data_type` modelled, `scenario` filled, control `no control`
  (W7155381670).
- *Biochar as a seed coating in pots* is not a field application:
  `exclude`, `no_defined_practice` (W7160110803).
- *Dates:* yields pooled over two seasons with costs priced in one year
  take the pricing year (W7165623453, 2009); a stated "2023–2024 period"
  is `2023..2024` (W7129779241).
- *The same PDF saved under two records* (preprint and published
  version): the record matching the PDF is kept, the other is
  `duplicate` (W7168281231).

**Settled at the check of batch 8 (Namita, 3 Dec 2026)**

- *Pigeon pea pruned as a hedgerow* and called alley cropping by the
  paper is `trees_in_farmlands` `alley`, even when its grain is sold
  (W4411191096, W4313570497).
- *Economic values found only in the abstract*, with no method, budget
  or control: `exclude`, `no_outcome_data` (W7211938661).
- *A cover crop inside a rotation* is paired with the same rotation
  without the cover crop when the paper compares them (MCS soybean
  against MS soybean, W4391939535).
- *A legume living mulch valued as fodder* stays `cover_crops`
  (W4301398683).
- *Labour-only tillage papers with a doubtful area basis* are kept,
  flagged `paper_inconsistent` (W4392205073).
- *A macadamia–coffee intercrop* is `shaded_perennials` coffee; a
  paper's projected years are kept, `data_type` modelled (W7164041355).
- *Cost figures that contradict each other and the paper's tables* are
  dropped (W4401180308).
- *A "total variable cost" that includes land hire and tree seedlings*
  is a full budget: Total Cost / Net Return / BCR (GRTC) (W4313570497).
- *A partial-budget net benefit that also subtracts an establishment
  cost* stays `Gross Margin` (W4411191096).
- *Change rows (ΔTR, ΔTVC, ΔNR) that repeat printed level rows* are not
  taken (W2469162511).
- *Values printed in a table in local currency and in the text in USD*:
  the table values are taken, the USD in `note` (W2531763885).

**Settled at the check of batch 9 (Namita, 3 Dec 2026)**

- *No-till whose surface cover is slashed weeds*, or where the methods
  never state residue retention, is `no_till`, not `no_till_residue`
  (W2586723037, W4221117797).
- *Dried Atella* (a local brewing residue) is `supplementation`, unless
  the paper says it was bought; swapping one bought feed for another is
  not extracted (W4307719664, W2998891084).
- *Enhanced rock weathering is not taken forward*: rock dust papers are
  `exclude`, `practice_out_of_scope` (W3135780608).
- *Forage budgets where every farm grows the same forage* compare no
  practice: `exclude`, `no_defined_practice` (W2164643919).
- *A grain legume clipped once with the clippings returned as manure* is
  not a forage practice: `exclude`, `no_defined_practice` (W2252774235).
- *"Reduced tillage" not defined further* is `min_till`; adoption
  drivers from a probit of one practice against another are kept, the
  `definition_used` saying so (W1503782707).
- *A printed total labour cost identical in every arm* is kept
  (W4307719664).
- *The same PDF under two records in different batches*: the record
  matching the PDF is kept, the other is `duplicate` (W4303415611).

**Settled at the check of batch 10 (Namita, 6 Dec 2026)**

- *Bamboo as the main product with food crops between its rows* is a
  plantation, as crops under a timber plantation: `exclude`,
  `practice_out_of_scope` (W3022181640).
- *Biochar factorial trials* pair each biochar treatment with the same
  fertiliser and amendment level without biochar, never all with the zero
  control (W7128004813).
- *Vermicompost, bokashi or compost applied with biochar* counts as
  fertiliser: `with_fertiliser` (W4413745194, W7128004813).
- *An industrial brewing residue* (brewer's spent grain) follows the
  Atella rule: `supplementation` unless the paper says it was bought; a
  market price used to value it is not "bought" (W4281668139).
- *Levels printed for the same farmers before and after* are kept as
  treatment (after) against control (before), `comparator_matches_vocab`
  `no` (W7162452532).
- *Use shares read from a rating or perceived-effectiveness table* are
  not adoption; nor is a joined item ("cover crops and shade trees") from
  a list of practices "available" (W7162452532, W7162441337).
- *A paper that may not be genuine* (accepted before received, values
  repeated across unrelated quantities) is kept with flag
  `integrity_concern` (W7169650774).
- *A paper that calls its analysis partial budgeting and counts variable
  costs only* is `budget_type` `partial`, even when the variable costs
  include inputs common to every arm (W2156825958, W4297359984).
- *A grass barrier valued as fodder but never fed* is `feed_mgmt`
  `planted_forage`, flagged `forage_not_fed` (W2156825958).
- *An MRR the paper's own dominance rule marks dominated* is left empty,
  "dominated" in the note; price-sensitivity curves are not read off
  (W2156825958).
- *A "NPV" that is only the discounted gross return* is not taken
  (W4297359984).
- *A stratified random draw from every farmer of a kind in the country*
  (all 444 dairy farmers) is `national` (W1926784474).
- *An "abstract-only" notice saved as the PDF* is `pdf_problem`
  (W7135071021).

**Settled at the check of batch 11 (auto, 6 Dec 2026; for Namita's review, see batch_011/decisions.md)**

- *A ratio built on a single cost line* (feed cost as a percentage of
  milk income) keeps the ratio code (`Cost Benefit Ratio (VCGR)`), with
  `other_costs` naming the one line (W3026363328).
- *An "income" or "profit" whose subtracted costs are never stated* is
  `Other (named)`, `costs_unknown` Yes, not `Net Return` (W4307122590,
  W2991597000).
- *"Practised" with no time reference* is `ever_vs_current` `unstated`
  (W7211931300, W2564068965).
- *Money values only from a non-African case*, in a paper whose African
  case is descriptive: `exclude`, `no_outcome_data` (W4321442903).
- *A practice cluster defined by a second, non-vocabulary practice*
  (feeds + manure, where many non-adopters also feed) has the vocabulary
  practice in both arms: the cluster rows are not extracted (W7202189361).
- *Fruit or olive orchards planted on cropland* as the main product are
  plantations, as bamboo (batch 10): rows not extracted (W1574444650).

**Settled at the check of batch 12 (auto, 6 Dec 2026; for Namita's review, see batch_012/decisions.md)**

- *A "return to labour" printed as crop yield per man-day* (kg coffee
  per man-day) is a physical productivity: `Other (named)`, not `Return
  to Labour` (W2582452341).
- *A 0/1 variable the paper names as training in a practice* ("trained
  in silage making") is not adoption: not taken (W2771645829).
- *Shares of farmers at each level of a use-frequency scale* (always,
  often, rarely) are kept as separate rate rows; mean scores on a
  frequency scale are not taken (W7108079258, W2771645829).
- *Treatment effects matched on survey data* (PSM ATT) are `data_type`
  `modelled`, as in W1503782707 (W3127371844).

**Settled at the check of batch 13 (auto, 06 Dec 2026; for Namita's review, see batch_013/decisions.md)**

- *An approximate point value* ("environ 20 %") is kept as printed, with "approximate" in `note`. Bounds ("plus de 90 %") are not taken, as ranges are not, and nor are word approximations with no numeral ("une cinquantaine") (W1956344097, W2240191307).
- *A "discontinuous use" share that is the complement of current use over all farmers*, never-users included, is not disadoption: not taken (W2462925081).
- *Model scenarios that change the feed and share an assumed milk-yield goal* are kept as bundles against the baseline, with the yield assumption in `other_practices`. The breed rule applies only when a practice change other than feeding leads the scenario (W2899579703).
- *Tied ridges* are in-field water harvesting (`out_of_scope`). A paper whose only other contrast is ridging against flat tillage (practice `other`) is `exclude`, `practice_out_of_scope` (W7113190546).

**Settled at the check of batch 14 (auto, 06 Dec 2026; for Namita's review, see batch_014/decisions.md)**

- *Scattered fruit trees at low density in a crop field* (10 mango or 60 coconut trees/ha in maize, maize the land use) are `trees_in_farmlands` `parkland`, even when fruit becomes most of the revenue. A separate block or orchard of fruit trees (twinning plots, macadamia orchards underplanted with crops) is a plantation, as in batch 11 (W2615784705, W4415424653).
- *One value printed for a span of model years* ("Years 2-4", the same in each year) is coded with the span (`Y2..Y4`), and the note says it is a per-year value, not a sum or an average (W2615784705).

**Settled at the check of batch 15 (auto, 06 Dec 2026; for Namita's review, see batch_015/decisions.md)**

- *A forage grass intercropped in a grain crop and cut, never fed* (oat rows in faba bean) is neither `cover_crops` nor `feed_mgmt`, as the harvested legume in a crop (batch 1): `exclude`, `no_defined_practice`. The forage_not_fed rule covers sole forage plots and barriers only (W2599257848).
- *An end-of-project adoption area that the project estimated farmers would reach* is kept, `data_type` `modelled`, as projected years are (W2557117713).

**Settled at the check of batch 16 (auto, 06 Dec 2026; for Namita's review, see batch_016/decisions.md)**

- *Hand-hoe planting basins dug in an otherwise untilled field* (conservation farming) are `ca_bundle` `min_till` with `water_harvesting` `yes`, kept as a bundle. Tied ridges stay out of scope (batch 13), because ridging is not reduced tillage (W2613884467).
- *A model built from the averages of a randomly sampled farmer survey* takes that survey's sampling (`local`), not `not_applicable` (W3189666198).
- *A pre-project share of a species that the paper says was not then used as the practice* (a fish-poison shrub that later served as green manure) is not adoption: not taken (W2099177671).

**Settled at the check of batch 17 (auto, 06 Dec 2026; for Namita's review, see batch_017/decisions.md)**

- *A record whose PDF and rows were already extracted and checked under another record in an earlier batch* is `exclude`, `duplicate`, naming that record, with every row dropped, even when its own DOI matches the PDF, so that a resolver does not edit a closed batch (W4384828467, duplicate of W4408309258).
- *Tree-count categories that count every tree on the farm* (woodlots, hedgerows, home gardens and boundary trees together) are not `trees_in_farmlands`: `exclude`, `no_defined_practice` (W2796301242).

**Settled at the check of batch 18 (auto, 06 Dec 2026; for Namita's review, see batch_018/decisions.md)**

- *A questionnaire that separates practices "performed in the area" from practices "you have"*: the household adoption share is the "you have" (ownership) column; the locality column is not taken (W7162068430).
- *Crops and gum trees "produced from the same land unit simultaneously"* (spatial gum agroforestry, Sudan) are `trees_in_farmlands` parkland, as scattered trees in a crop field (batch 14). The bush-fallow cycle stays `improved_fallow` (W1552617394).

**Settled at the check of batch 19 (auto, 06 Dec 2026; for Namita's review, see batch_019/decisions.md)**

- *Adopter and non-adopter counts in a sample stratified by adoption* (a roster split into adopters and non-adopters, with random draws from each) are kept as a `number_farmers` count out of the sample, never turned into a share. The note says the split is a sampling design (W7162127146, W4416232564).

**Settled at the check of batch 20 (auto, 06 Dec 2026; for Namita's review, see batch_020/decisions.md)**

- *Shares that split a practice's users or disadopters between its variants*, summing to 100 (basins 96% / ripping 4% of disadoption cases; hand hoe / bullock / old ridges among minimum-tillage users), are not adoption or disadoption rates: not taken (W2804672913, W2893609950).

**Settled at the check of batch 21 (auto, 07 Dec 2026; for Namita's review, see batch_021/decisions.md)**

- *A predictor's significance when the paper states its own level* (a summary table marking effects "weakly positive, significant at 15 percent") is written at that level ("yes at 15%"), with the printed p-value, not at a cut-off the extractor chooses (W3124379158).

**Settled at the check of batch 22 (auto, 07 Dec 2026; for Namita's review, see batch_022/decisions.md)**

- *Summary-statistics means by adoption group*, printed with no test or stars, when the paper compares the groups through a treatment-effect model, are not taken as cost_return rows; the paper's comparison is the effect. Group means that the table itself tests against non-adopters are kept (W4392095700; compare W2803753054).
- *Agroforestry that the paper explains only as live hedges around the plots and trees kept for their leaves or fruit* is not `trees_in_farmlands`: `exclude`, `no_defined_practice`. Undefined agroforestry stays `trees_in_farmlands` only when the paper gives no description (W4406043850).
- *A variety that the paper names as part of the practice package* (a section titled "improved variety and manure (SRIA)", and seed priced higher in the practice budget) is marked in `improved_varieties`, even when the budget does not name the variety. The basis goes in `note` (W2624800987).

**Settled at the check of batch 23 (auto, 07 Dec 2026; for Namita's review, see batch_023/decisions.md)**

- *Forage legumes sown and costed on the farm and fed to pigs as a supplement to a commercial diet* are `feed_mgmt` `supplementation`. The pig exclusion of batch 6 rests on a by-product diet, and the micro-livestock rule rests on the animal (W7111430927).
- *A certification premium printed as its own benefit line* is `Other (named)`, not `Gross Return`: it is a revenue component, not the revenue of a product (W4390401153).
- *A single cost line that is not an input* (membership fees, loan interest) also follows the batch 5 single-line rule: `Variable Cost`, with `other_costs` naming the line, not `Fixed Cost` (W7106320034).

**Settled at the check of batch 24 (auto, 07 Dec 2026; for Namita's review, see batch_024/decisions.md)**

- *A CA adopter defined as anyone using at least one of the three CA principles*, when the paper's own table shows rotation alone (not a vocabulary practice) to be a large share, is an umbrella: the adopter rates and their drivers are not taken. Shares of the combinations that include minimum soil disturbance are kept (W4406966892).
- *A co-adoption share of a vocabulary practice paired with a non-vocabulary practice* (manure with tree intercropping) is not taken when the practice's own rate is printed (W7153184513).

**Settled at the check of batch 25 (auto, 07 Dec 2026; for Namita's review, see batch_025/decisions.md)**

- *Stubble tillage* (stubble kept on the surface and mixed in by rough tillage after harvest), which the paper calls conservation or reduced tillage, is `ca_bundle` `min_till_residue`, not residue incorporation (W2111869248).
- *An agroforestry adoption share whose parts are vocabulary practices* (agrosilvicultural and silvopastoral systems, with a small non-vocabulary remainder) is kept as `trees_in_farmlands`, the split in `note`; the batch 24 umbrella rule applies only when a non-vocabulary part is large (W3113007521).
- *A share of farmers who cut trees from their cocoa farms*, printed also as an intention and with mixed reasons (timber, competition), is not disadoption of shade: not taken (W4390233068).
- *Mean household land under parkland* (cropland with scattered trees) is kept as `area_ha` `ha_per_farm`, as mean CA area is (W4415163027).

**Settled at the check of batch 26 (auto, 07 Dec 2026; for Namita's review, see batch_026/decisions.md)**

- *A multinomial choice among CA principles with minimum soil disturbance as the reference category* (soil cover, or rotation/intercropping, against minimum tillage alone, among CA farmers) is kept as drivers of one practice against another, as batch 9. The note says that the sign is for the alternative over min_till (W4284710482).

**Settled at the check of batch 27 (auto, 07 Dec 2026; for Namita's review, see batch_027/decisions.md)**

- *A subsample of a national survey (LSMS-ISA) limited to regions the authors chose on purpose*, with households random inside them, is `local`, `sampling_area` the printed regions. `national` stays for draws across the whole country (W7127917508).
- *A table of main feed sources beside a table of the farmer's own feed-improvement practices*, for the same farmers and feeds: only the practice table is taken, as the household's own practice column (batch 18) (W4230329786).

**Settled at the check of batch 28 (auto, 07 Dec 2026; for Namita's review, see batch_028/decisions.md)**

- *A "dominant system" share in a table of agroforestry farms* (agrosilviculture 77-100% of cocoa AFS orchards, the alternatives other agroforestry types) splits the practice's users between variants, as batch 20: not adoption (W7203948207).
- *A driver that cannot vary in the sample* (Sex in an all-women sample, absent from the model) is kept as printed with a note, as part of the paper's integrity concern, not dropped (W7160592635).

**Settled at the check of batch 29 (auto, 07 Dec 2026; for Namita's review, see batch_029/decisions.md)**

- *Programme counts from unpublished ministry or project monitoring reports that a thesis collected as its own secondary data* (district CA reports, "Unpublished" in the references) are `project_records`, and the paper stays in; a figure quoted from a published report remains `only_secondary`, as batch 28 (W2587156763).
- *A practice share whose base is all land in a region* (cocoa agroforestry as 18% of total state land cover) is kept as `share_area` with the base in `denominator` and a note not to pool it with shares of farm or crop land; the share of the crop's own land is the adoption figure (W4407111456).

**Settled at the check of batch 30 (auto, 07 Dec 2026; for Namita's review, see batch_030/decisions.md)**

- *"Conservation tillage" that the paper defines only as mulching* (crop residue, grass or manure as soil cover, with no reduction of tillage described, even when the stated aim is to minimise soil disturbance) is not `ca_bundle`: the rows are not taken, as mulch alone (batch 25). A tillage the paper describes (stubble tilled in, batch 25) stays `min_till_residue` (W7117784435).
- *Programme farms that the paper says discontinued the practice during a study* (and were replaced) are kept as a `disadoption` count, never a share, with a note that it may be study attrition (W4296123576).

**Settled at the check of batch 31 (auto, 07 Dec 2026; for Namita's review, see batch_031/decisions.md)**

- *Thinning of regenerating stems inside FMNR* (one of the techniques that FMNR users report for managing the trees they keep) is part of the practice, not disadoption. The batch 4 thinning rule covers shade trees removed from a shaded perennial. Shares of users by management technique are not taken, as batch 20 (W7107951677).
- *A survey sample that mixes project areas with non-project control areas*, with figures not split, keeps `context` `within_project`, and a note on every row says that the sample is mixed and must not be read as project-only (W4328089087, W4412646907).

**Settled at the check of batch 32 (auto, 07 Dec 2026; for Namita's review, see batch_032/decisions.md)**

- *Cover crops that the paper describes as harvested crops* (the farmers list "they are vegetables" as a benefit, or the paper gives pumpkins intercropped with maize as the example) are a harvested intercrop, not `cover_crops`: the rows are not taken. As with undefined agroforestry (batch 22), undefined cover cropping stays `cover_crops` only when the paper describes it nowhere. Green manure rows are unaffected (W2405125897).

**Settled at the check of batch 33 (auto, 07 Dec 2026; for Namita's review, see batch_033/decisions.md)**

- *A count printed in a table header that contradicts the paper's own methods and the table's own pooled means* (users 100 of 200, where the methods and the model use 120 and the pooled means are not the 50/50 average) is dropped, as figures that contradict the paper's tables are in batch 8; the drivers from the model are kept (W3004545078).

**Settled at the check of batch 34 (auto, 08 Dec 2026; for Namita's review, see batch_034/decisions.md)**

- *Areas printed in acres* (FMNR acreage, planted-pasture acres) are kept as printed, `unit` `acres` or `acres_per_farm`, `measure` `area_ha`, never converted, with a note not to pool them with hectare rows until the unit list has acre values (W4406372983, W3096461872).

**Settled at the check of batch 35 (auto, 08 Dec 2026; for Namita's review, see batch_035/decisions.md)**

- *Adoption shares within groups of households in a descriptive table* (by region, by sex of head) are kept as rates, all groups alike. Shares within groups defined by another practice or a driver (herbicide users, earlier practice experience) are cross-tabs of a driver: not taken. A count of farmers who practised the practice before the project is kept as a `pre_project_baseline` count (W2108584967).
- *Shares of all sampled households whose "major" or main practice is each of several different practices* (minimum tillage 29%, alley cropping 11%, summing to well under 100) are kept as rates, as a lower bound of use, as main-practice shares were in batches 14, 29 and 30. Batch 20 covers only a split of one practice's users between its variants (W4362714590).

**Settled at the check of batch 36 (auto, 08 Dec 2026; for Namita's review, see batch_036/decisions.md)**

- *Communal enclosures of natural vegetation that are cut and carried all year* (bottomland enclosures; exclusion areas regrown after weed clearance), never grazed and with no forage planted, are neither `rotational_grazing` `deferred` nor `feed_mgmt`: not taken. An enclosure planted with improved forage and cut and carried is `feed_mgmt` `planted_forage` (W2116103432).
- *Survey-round (year) dummies in an adoption model* are kept as printed, as in batch 21, with a note that they are time fixed effects and not household drivers (W2158402964).
- *A minimum-tillage category that the paper defines as including Zai or planting basins*, with plots not split by technique, gets `water_harvesting` `yes` as batch 16 does, with a note that the bundle covers only some plots (W4390099880).

**Settled at the check of batch 37 (auto, 08 Dec 2026; for Namita's review, see batch_037/decisions.md)**

- *Indigenous trees that farmers deliberately retain or integrate in their own grazed pastures* (sedentary dairy farms, trees kept to improve the pasture, some species planted) are `silvopasture`, as planted trees on rangeland are in batch 30. The vocabulary's excluded "unmanaged natural tree cover" is open rangeland where no one manages the trees (W4286274596).

**Settled at the check of batch 38 (auto, 08 Dec 2026; for Namita's review, see batch_038/decisions.md)**

- *A zero use figure of a vocabulary practice, printed in the same use column as the practice rows taken* (biochar used by 0 of 24 farmers, 0%), is kept as a rate, as a printed value. The note says when no farmer knew the practice either (W4405535746).

**Settled at the check of batch 39 (auto, 08 Dec 2026; for Namita's review, see batch_039/decisions.md)**

- *Minimum tillage that a paper defines only by tillage frequency* ("tilling once a year or less, including no-tillage", against more than once a year), with no-till and once-a-year ploughing not split, is fewer ploughings of the whole field (batch 1): not `ca_bundle`; a paper whose only practice it is is `exclude`, `no_defined_practice` (W4386316622).
- *Rainfed lowland direct seeding* against transplanting is kept as `dsr`, with a note on every row not to pool it with irrigated DSR without a check. The vocabulary excludes rainfed rice only from `awd` (W7204741874).
- *A deliberate-planting share among farmers who all hold farm trees* (planted 84%, retained only 16%, none 0%) is kept as the paper's adoption figure, with a note that it is not the share holding `trees_in_farmlands`; its drivers are planting against retention (batch 9). The batch 20 split rule applies when the base is the practice's users, not all sampled farmers (W4405827831).

**Settled at the check of batch 40 (auto, 08 Dec 2026; for Namita's review, see batch_040/decisions.md)**

- *A CA adopter defined as anyone practising any one of several components, where a non-vocabulary component alone counts* (reduced tillage, mulching, residue retention or rotation "in isolation or in combinations"), is an umbrella even when the paper prints no split: the rates and drivers are not taken, as batch 24. A paper whose only other practice is out of scope is `exclude`, `practice_out_of_scope` (W2963729074).

**Settled at the check of batch 41 (auto, 10 Dec 2026; for Namita's review, see batch_041/decisions.md)**

- *A text share of a group whose count the table prints* (a cluster's "7.5% (11)" beside the table's N = 11) is not taken as a second row; table comes before text. When the table itself prints the count and the share in one row, both are taken, also when a companion paper on the same survey already carries the count, with a do-not-pool note (W2105472558, W4388795988).

**Settled at the check of batch 42 (auto, 10 Dec 2026; for Namita's review, see batch_042/decisions.md)**

- *A sentence or table that exists only as an image in a scanned PDF with no text layer* is `table_image` (flag `table_image`) on every row, including values printed in running text. Its quotes are transcriptions that the checker cannot find, so the paper's rows count only after OCR or a person's acceptance of the by-eye reading (W1790400493).

**Settled at the check of batch 43 (auto, 10 Dec 2026; for Namita's review, see batch_043/decisions.md)**

- *The objective value of a whole-farm linear programme* (risk-free or risk programming, a 5 ha farm whose activities are all the practice), even when the paper calls it "the net present value of the farm profits", is `Other (named)`, not `Net Present Value`, so whole-farm optima are never pooled with per-ha NPVs of the practice (W251369013).
- *A gap between a printed total and its parts that is within the rounding of a value printed to whole units* (NB 908.5 against GB 925.8 - TVC 17) is not `paper_inconsistent`; the rows of the table are treated alike, with the arithmetic in `note` (W2997147237).

**Settled at the check of batch 44 (auto, 10 Dec 2026; for Namita's review, see batch_044/decisions.md)**

- *Leaves of native browse trees collected from open grazing land or natural vegetation and fed as a supplement* (wild olive, red thorn), with nothing grown or planted on the farm, are not `feed_mgmt` `supplementation`: `exclude`, `no_defined_practice`, as natural vegetation cut and carried is not `feed_mgmt` (batch 36) (W2482989198).
- *Outdoor lysimeters filled with field soil on a station farm* (2.0 x 1.0 x 1.6 m, costed per ha) are a field application, not pots: the pot rule (batch 7) is kept for containers and seed or nursery bags (W3212139098).

**Settled at the check of batch 45 (auto, 10 Dec 2026; for Namita's review, see batch_045/decisions.md)**

- *A sample made up only of users of an umbrella CA* (every respondent "applies CA techniques", where mulching, residue re-use or manure alone counts), with a table splitting them between single techniques and "All", is not the batch 20 split of a practice's users. The shares and counts of the combinations that include minimum soil disturbance are kept, as batch 24, with a note on every row that the base is CA practitioners only, so the shares are not population rates (batch 39) (W4401369556).
- *Two model columns that print the same coefficients and stars* (a pooled model with country dummies and the same model with country-level policy variables) are both kept as printed. Each twin row notes that the two are not independent estimates and must not be counted twice (W2660731079).

**Settled at the check of batch 46 (auto, 10 Dec 2026; for Namita's review, see batch_046/decisions.md)**

- *A data-collection period printed only as a start year and a length* ("began in 2021", "within the period of three years") is not turned into an end year: a value with no year of its own is left with `year` empty and the printed wording in `note`, not coded `2021..2023` (W4410903633).
- *A table N that counts respondents to a follow-up question* (years of implementation), which does not match the printed shares, is not the adopter count: the batch 41 table-before-text rule does not apply and the text shares are kept (W4400120316).

**Settled at the check of batch 47 (auto, 10 Dec 2026; for Namita's review, see batch_047/decisions.md)**

- *A table column headed households whose printed counts and shares fit another base* (Malawi counts and shares that fit the 277 plots with a harvest, not the 201 households) is kept as printed, as households, with a note giving the other base and not to pool without a check; the measure is never recoded to a base the paper does not state (W2974037726).
- *Background "adoption rates" in a study-area description with no source, base, year or adopter definition*, where the paper's own sample drawn from the same programmes' lists of adopters includes many farmers without the practice, are not taken: the programme's adopter is an umbrella (batch 40) and the figure is not shown to be the paper's own (batch 28) (W2974037726).
- *A driver label with OCR errors in the text layer* ("Frequendy", "Tide deed") is written in `driver` as printed on the page image, while the quote keeps the text-layer spelling so the quote check finds it; the note gives both (W61759382).

**Settled at the check of batch 48 (auto, 10 Dec 2026; for Namita's review, see batch_048/decisions.md)**

- *A one-season sole herbaceous legume fallow (mucuna) whose residues are returned before the crop*, called an "improved fallow" by the paper, is `cover_crops` `green_manure_rotation`. The batch 4 `improved_fallow` rule covers trees budgeted as a fallow (W2164980058).
- *A CA adopter defined as using at least two of minimum tillage, cover crops and rotation*, so that cover crops with rotation qualify without minimum soil disturbance, is an umbrella. The adopter rate and its model are not taken, and only combinations that include minimum soil disturbance would be kept, as in batch 24. The separate models for each practice are kept (W2999153528).

**Settled at the check of batch 49 (auto, 10 Dec 2026; for Namita's review, see batch_049/decisions.md)**

- *Counts from a programme's records for a community after the programme has left it* (Monde zeros for 2012-2013, after ACHM terminated its operations there in 2011) are kept `within_project`, as programme records are (batch 29). A note on each row says they are post-exit counts of sustained use, not to be pooled with in-programme counts without a check (W2124260693).

**Settled at the check of batch 50 (auto, 10 Dec 2026; for Namita's review, see batch_050/decisions.md)**

- *A bivariate test of an adoption association* (Fisher's exact p-values, a one-way ANOVA F of a driver across adoption groups, or its Bonferroni post-hoc mean differences) is not a driver estimate. It is not taken, as chi-square tests are not (batches 18 and 30) (W7165125346, W2928644703).

**Settled at the check of batch 51 (auto, 10 Dec 2026; for Namita's review, see batch_051/decisions.md)**

- *A tree-crop "mixed intercropping" that the paper says is mainly cocoa with fruit trees (coconut, mango) and food crops* is `shaded_perennials` cocoa, as the macadamia-coffee intercrop (batch 8); its multinomial drivers against home garden are kept as one practice against another, with a note not to pool with shaded-cocoa adoption without a check (W4287308112).

**Settled at the check of batch 53 (auto, 11 Dec 2026; for Namita's review, see batch_053/decisions.md)**

- *A lone zero use share of a vocabulary practice* (green manure A = 0% in a list of organic practices), in a paper where no other row is taken and that practice is never studied as an intervention, does not keep the paper in. Batch 38 keeps a zero only beside practice rows that are taken (W7147092916).
- *A random draw from a frame that holds only households already practising the practice* (5,500 agroforestry-practising households) is `not_representative`, as a sample of adopters only is. A random last stage does not make it `local` (W4400303324). Likewise, *households chosen on purpose as beneficiaries before a random draw among them* are `not_representative` (W4406369199, matching its companion W4406372983).
- *A total cost that the paper describes only as "all expenses" from land acquisition to transport*, with nothing itemised, is `costs_unknown` Yes with the item columns empty. The named items go in `note`, and the outcome and `budget_type` `full` follow the paper's statement (W4414736843).

**Settled at the check of batch 54 (auto, 11 Dec 2026; for Namita's review, see batch_054/decisions.md)**

- *An undefined "agrisilviculture" row in a multiple-response table of agroforestry systems*, listed beside the separate practices it may overlap (alley cropping, multipurpose trees, taungya, home gardens), is kept as `trees_in_farmlands`, as undefined agroforestry (batch 22). Each row notes that it must not be pooled or summed with the other rows. The batch 24/40 umbrella rules apply only when the paper states an adopter definition in which a non-vocabulary part alone counts (W7203723691).

**Settled at the check of batch 55 (auto, 11 Dec 2026; for Namita's review, see batch_055/decisions.md)**

- *FMNR that a survey defines as protecting trees in agricultural landscapes with grazing restricted*, even when the thesis stresses fodder and forestry products and the land is grazed, is `trees_in_farmlands` (the vocabulary synonym), with a note not to pool it with crop parkland without a check. The batch 37 `silvopasture` rule is kept for trees retained in the farmer's own grazed dairy pasture (W7214133001).

**Settled at the check of batch 56 (auto, 11 Dec 2026; for Namita's review, see batch_056/decisions.md)**

- *A share of village cropland in mapped density classes of a practice* (Dense and Medium FMNR from the author's own land-cover mapping) is kept as `share_area`, each class its own row, with notes not to sum classes or pool with household shares; a class that joins low use with none is not taken. The batch 29 share-of-land rule covers it (W3081237070).
- *Wards or villages chosen because they hosted a programme's demonstrations, where the paper says farmers there were supported to implement the practice* are `within_project` with a mixed-sample note, as batch 41; areas where a practice is only promoted, or where it predates the promoters, stay `non_project`, as batch 13 (W2727743593, W3081237070).

**Settled at the check of batch 57 (auto, 11 Dec 2026; for Namita's review, see batch_057/decisions.md)**

- *Poultry manure fed to dairy cattle as a protein supplement*, not said to be bought, is `feed_mgmt` `supplementation`, as the Atella and brewer's spent grain by-products (batches 9 and 10); the batch 44 exclusion stays for browse collected from natural vegetation (W2142832762).
- *Earth bunds* are a water-retention structure, coded `water_harvesting` (out of scope), as tied ridges (batch 13); a paper whose other measures are mulch or pooled conservation is `exclude`, `practice_out_of_scope` (W2148835344).
- *The year at which a modelled cumulative NPV turns positive*, printed in the text for each scenario, is a `Payback Period` (discounted), with a note when the paper does not use the term (W4286354863).
- *Coordinates printed for "the area around" a village that is itself the row's site string* are kept as a point; the location-pass rule on study-area coordinates covers only sites inside a larger printed area (W2038580029).

**Settled at the check of batch 58 (auto, 11 Dec 2026; for Namita's review, see batch_058/decisions.md)**

- *Family labour valued at the hired rate for the major operations, with only family weeding labour unvalued* (a farmers' scenario set beside a fully costed one), is `labour_valued` `no`, with the valued operations in `note`. The rules have no partial value, and `yes` is kept for full valuation (W2267834296).
- *Subgroup or stratum means whose group size is not printed* take an empty `replicates`, not the survey total. A stratum defined on a measured subsample takes that subsample's printed n (53 measured farmlands), with a note (W4390227361).

**Settled at the check of batch 59 (auto, 11 Dec 2026; for Namita's review, see batch_059/decisions.md)**

- *A k-means or latent-class practice cluster* is kept as a bundle against the paper's reference cluster only when the paper names the cluster by the vocabulary practice and none of its printed counts shows many members without the practice. When the paper's own counts show that the cluster holds more households than all users of the practice in the sample, or the practice is only at average use in the cluster, the cluster is an umbrella, as in batches 24 and 40: its rows are not taken (W3167869633; kept: W4413287437).

**Settled at the check of batch 60 (auto, 11 Dec 2026; for Namita's review, see batch_060/decisions.md)**

- *A paper's own measured carbon stock valued at an assumed carbon price and set against a crop trade-off borrowed from another study*, with no with/without comparison of returns and nothing paid, is not the paper's own outcome data, as borrowed sequestration rates times an assumed price are not (batch 1): `exclude`, `no_outcome_data` (W2997601564, W4402750297).
- *Silvopoultry* (poultry ranging among trees) is not `silvopasture`, which the vocabulary defines for pasture with ruminants in mixed and dairy systems: `exclude`, `no_defined_practice` when no other practice is studied (W7201996893).
- *A survey budget that values family labour at a shadow wage estimated from a production function* stays `survey_reported`, `labour_valued` `yes`; only an assumed output or input price makes it `modelled` (W2172121540).

**Settled at the check of batch 61 (auto, 11 Dec 2026; for Namita's review, see batch_061/decisions.md)**

- *Counts of respondent types in a purposive or quota sample whose groups the researchers fixed or chose for being at a stage of the practice* (equal quotas of 5 per self-identified group; a snowball subset of "evaluating farmers" that the paper says "are neither adopters nor non-adopters") are the sample's composition, not adoption: not taken, and a paper whose only rows they are is `exclude`, `no_outcome_data`. Batch 19 is kept for adopter and non-adopter counts drawn at random from an adoption-stratified roster (W2922256634, W3163668710).

**Settled at the check of batch 62 (auto, 15 Dec 2026; for Namita's review, see batch_062/decisions.md)**

- *Two different papers in the same batch that print the same trial's economic figure* (a 2019 soil-loss paper and a 2020 agronomy paper with the same VCR chart, their only shared values): the record that documents the economics (prices, exchange rates, feedstock) keeps the rows; the other is `exclude`, `duplicate`, naming it, with every row dropped (W2949649168, duplicate of W3016427356).

**Settled at the check of batch 63 (auto, 15 Dec 2026; for Namita's review, see batch_063/decisions.md)**

- *A herbaceous legume broadcast as a fallow of one or two years and ploughed in before the crop* (Crotalaria, Pueraria), which the paper calls a cover crop even when it also calls it an improved fallow or a shrub, is `cover_crops` `green_manure_rotation`, as the one-season mucuna fallow of batch 48. The batch 4 `improved_fallow` rule stays for trees (W2022177538, W2124770514).
- *The two treatment-effect columns of an endogenous switching regression* (ATT and ATU, whose printed difference is the paper's transitional heterogeneity) are two incremental rows, `value_con` empty, even when the text calls them each arm's level (W7116853764).

**Settled at the check of batch 64 (auto, 15 Dec 2026; for Namita's review, see batch_064/decisions.md)**

- *A before/after total that sums the gains of several sequential phases, where the vocabulary lever is added only in the last phase* (water, then more forage, then a concentrate, each for two weeks), is mostly not the practice's value: those rows are dropped. The values built on the final phase, with the whole bundle in place, are kept as a bundle (W7171844472).
- *A text comparison with "the conventional system" whose control value cannot be the row's own trial set's control* (its labour cost lies outside that set's printed control range at the same daily rate) keeps the treatment value as an observational row (`no control`, `value_con` empty), as comparisons across trial sets are never built (W2770342536).

**Settled at the check of batch 65 (auto, 15 Dec 2026; for Namita's review, see batch_065/decisions.md)**

- *A paper that prints, for one of its sites, a second version of a trial and seasons already extracted and checked under another record in an earlier batch*, with values that differ and no stated reason, has those site rows dropped as duplicates of the checked record. Its other sites, which have no counterpart, are kept. Which version stands is listed for a person (W2227261488, Zidyana rows; W1564413558 kept).

**Settled at the check of batch 66 (auto, 15 Dec 2026; for Namita's review, see batch_066/decisions.md)**

- *A ratio whose paper states only its cost base* ("ratio of benefit to cost that vary"), with values that compute as gross return over that base, is coded by what was calculated (`Benefit Cost Ratio (GRVC)`), as batch 3. `Benefit Cost Ratio (Unspecified)` stays for a ratio printed with no formula at all (W2327582984; compare W2254011632).
- *A factorial of tillage systems in which the paper names no control and only ranks the combinations* (minimum tillage beside harrowed flat, bed and ridge, with the only direct comparison in words) keeps the vocabulary practice's values once, as observational rows (`no control`). It is not paired with each alternative system. The batch 1 factorial rule applies only when the paper has a control of its own (W2066673410).

**Settled at the check of batch 67 (auto, 15 Dec 2026; for Namita's review, see batch_067/decisions.md)**

- *Measured trial yields valued at one unit price per crop for every site and year, with no stated source and converted at an exchange rate from years after the trial*, are `modelled`, as measured yields with assumed prices (rules s4, batch 23 W7169711312) (W2577446921).
- *A median printed in parentheses under a mean in a sensitivity table* is taken as its own row, with a note not to pool it with the means (W1569837444).

**Settled at the check of batch 69 (auto, 15 Dec 2026; for Namita's review, see batch_069/decisions.md)**

- *A count printed in the text that contradicts the paper's own table count and pooled means* (113 adopters in the text, N = 105 in the table, whose pooled means fit only 105) is replaced by the table count, with the text count and `paper_inconsistent` in `note`. A share printed only in the text is kept with a note that it fits neither count. This is the mirror of batch 33 (W2460813874).
- *A share or count that a chapter cites to a published report of its own programme, where a co-author of the chapter wrote that report*, is `only_secondary`, as any published report is under batch 28. The co-author link does not make it the paper's own data (W1588605209).

**Settled at the check of batch 70 (auto, 16 Dec 2026; for Namita's review, see batch_070/decisions.md)**

- *A co-adoption share of two vocabulary practices* (alley cropping with zero tillage, zero tillage with cover cropping) is not taken when each practice's own rate is printed, as a vocabulary practice paired with a non-vocabulary one is not (batch 24). A pair is kept only when the paper defines it as one practice, such as a CA adopter that requires minimum soil disturbance (W4377139140).
- *A certainty equivalent, or a technology value imputed from certainty equivalents*, under an assumed risk-aversion coefficient is `Other (named)`, `data_type` `modelled`, with the coefficient in `scenario`, never a return. Values at a risk-neutral coefficient (rho = 0), which repeat the mean net returns, are not taken again (W2922376537).
- *A fattening "total revenue" that values the whole marketing weight with no purchase price of the animal netted*, and a "gross margin" built on it, are `Other (named)`, with the formula saying that the animal's purchase price is not netted. This applies the batch 1 fattening rule to the margin as well as the revenue (W2550511988).

**Settled at the check of batch 71 (auto, 17 Dec 2026; for Namita's review, see batch_071/decisions.md)**

- *A year that is only the publication year of a cited price or data source* (a maize price "(FAOSTAT, 2017)" in a table note) is not a price year: `measurement_year` is left empty with the citation in `note`, as an access date is (W4205297370; batch 66 W4307623769).

**Settled at the check of batch 72 (auto, 17 Dec 2026; for Namita's review, see batch_072/decisions.md)**

- None. Every decision applied an existing rule (batches 4, 13, 16, 24/40, 35, 46, 50, 58, 66; rules 0.3.2 dates).

**Settled at the check of batch 73 (auto, 17 Dec 2026; for Namita's review, see batch_073/decisions.md)**

- *Adoption rates from the Diagne average-treatment-effect framework* (ATE potential adoption rate, ATE1 among the exposed, ATE0 among the non-exposed) are kept as `share_households`, `data_type` `modelled`, as estimated rates farmers would reach (batch 15) and as treatment effects on survey data (batch 12). Each row notes that it is a model prediction: not to be pooled with observed rates, and not independent of the observed JEA. ATE0 also notes that it is a counterfactual for farmers who never heard of the practice (W2970963378).

**Settled at the check of batch 74 (auto, 17 Dec 2026; for Namita's review, see batch_074/decisions.md)**

- *Zaï or planting pits that the paper describes only as pits that capture water and concentrate manure or compost*, with no statement that the rest of the field is left untilled and no contrast with ploughed fields, are `water_harvesting` only (out of scope). A paper whose other practices are also out of scope is `exclude`, `practice_out_of_scope`. The batch 16 / 36 `ca_bundle` `min_till` with `water_harvesting` coding needs the paper to describe the pits or basins as dug in an otherwise untilled field, or to place them in a minimum-tillage category (W4413378510, W2996458096; batches 23 and 43).

**Settled at the check of batch 75 (auto, 17 Dec 2026; for Namita's review, see batch_075/decisions.md)**

- *A median of respondents' own guesses of the share of farmers in their community who use a practice* (each farmer scoring 0-100 "perceived adoption") is a perception, not an observed adoption rate: not taken, as ratings are not (batch 10) and locality figures are not (batch 18). Batch 74's village figures agreed by key informants in a group stay a separate case (W7199011073).

**Settled at the check of batch 76 (auto, 17 Dec 2026; for Namita's review, see batch_076/decisions.md)**

- *A banana grid interplanted with maize* (banana "arranged in a rough grid shape" on about as much land as the maize, in a thesis that says no woody component has been introduced) is a harvested intercrop, not `trees_in_farmlands`: `exclude`, `no_defined_practice` when no other practice is studied. Batch 6 keeps banana only as the shade in coffee, and batch 14 keeps tree palms only scattered at low density in a crop field (W3169886842).

**Settled at the check of batch 77 (auto, 17 Dec 2026; for Namita's review, see batch_077/decisions.md)**

- *Odds ratios whose size or SE cannot fit the descriptive scale the paper gives for the variable* (an OR of 4.5 per year of experience with an SD of 14 years; a "0/1" variable with a mean of 15) are kept as printed. Each such row gets a `paper_inconsistent` note, because adoption rows have no flag column. This is not an `integrity_concern` when Exp(B) = e^B and Wald = (B/SE)^2 hold (W2024310186).
- *Key-informant adoption shares printed in the text with no base, method or definition* ("key respondents reported ... (60%)", "are said to be practicing") are not taken when the paper's own household survey contradicts them (batch 47). The batch 74 key-informant figures needed village figures agreed in a group by a described method (W4387501066).

**Settled at the check of batch 78 (auto, 22 Dec 2026; for Namita's review, see batch_078/decisions.md)**

- *Shares of farmers who declare having protected a tree species when clearing land for slash-and-burn crop fields* (baobabs left standing in maize and cassava fields) are `trees_in_farmlands` parkland retention, as scattered retained trees in a crop field (batches 14, 18, 39, 55), even when a text sentence also names home gardens and the paper is about conserving one species. Each row notes that it must not be pooled with crop parkland without a check (W1986961539).
- *A bar in an agroforestry-technology chart that names only a tree type* ('Multipurpose trees & shrubs'), with no arrangement on cropland, is not taken. Batch 54 keeps an undefined type only when its name implies crops (agrisilviculture). 'Conservation hedges' are hedgerows, so they are `boundary_plantings` (W7215655816).

**Settled at the check of batch 79 (auto, 22 Dec 2026; for Namita's review, see batch_079/decisions.md)**

- None. Every decision applied an existing rule (batches 1, 8, 11, 13, 16, 20, 29, 41, 46, 53, 54, 56, 70, 73/75; rules s3 replicates and locations).

**Settled at the check of batch 80 (auto, 22 Dec 2026; for Namita's review, see batch_080/decisions.md)**

- *Planting basins listed only in a table of conservation agriculture practices* (beside rotation, residue retention, timely planting), with no description of the basins, are not placed in a minimum-tillage category: they are `water_harvesting` only and are not taken, as batch 74. A CA definition whose first principle is minimum soil disturbance does not make every listed item a tillage practice (W4387477445).
- *A tree adopter group that the paper defines to include herbaceous legumes* ('fertilizer trees and shrubs' as 'leguminous trees and herbaceous legumes'), with a grain legume such as pigeon pea a large share of the species named and no split by species, is an umbrella, as batches 24 and 40: the rates and drivers are not taken, and a paper with no other practice is `exclude`, `no_defined_practice`. A paper on one tree species stays as batch 79 (W2899535743; compare W3159599006).

**Settled at the check of batch 81 (auto, 22 Dec 2026; for Namita's review, see batch_081/decisions.md)**

- None. Every decision applied an existing rule (batches 1, 9, 21, 22, 27, 34, 35, 45, 69, 71, 77).

**Settled at the check of batch 82 (auto, 22 Dec 2026; for Namita's review, see batch_082/decisions.md)**

- *A planted-against-retained split in a sample chosen for holding the practice* (cocoa farmers selected for having shade trees: 79 introduced shade, 12 pre-existing only) is a split of the practice's users, as batches 20 and 28, not adoption. A paper with no other row is `exclude`, `no_outcome_data`. Batch 39 keeps such a split only when the sample was not chosen on the practice (W3049335483; compare W4405827831).

**Settled at the check of batch 83 (auto, 22 Dec 2026; for Namita's review, see batch_083/decisions.md)**

- None. Every decision applied an existing rule (batches 3, 8, 9, 21, 24, 27, 29, 44, 47, 53, 54, 77; location pass renamed units).

**Settled at the person QC (Namita, 24 Dec 2026)**

- *Model runs under alternative scenarios are out of scope.* A sensitivity analysis or what-if run (changed prices, costs, yields, wages, discount or interest rates, subsidies, certification, carbon prices or payment schemes, risk aversion, simulated shocks or weather years, policies, forecasts after the study) is not extracted. Only the model's base case is: the run the paper calls base, baseline, actual, current or default, or the one at the prices and yields observed in the study. When a paper prints only alternative runs and no base case, nothing of the model is taken. Rows that are not scenarios stay: groups of farmers, the actual prices of historical periods, econometric specifications, treatment effects (ATT, ATU), the discount rate of an NPV. Carbon value that no one was paid is a scenario. Applied to batches 1 to 83: 1,219 rows dropped in 63 papers, each with its reason (the decision on every scenario label is in extractions/fulltext/rule_scenarios_2026-12-24.csv). W1574444650 (Senegal Faidherbia, Table 4.15 and the other carbon-payment tables) is the case that raised it; its Table 4.14 budget with and without trees is kept.
- *A paper the scenario rule leaves with no row is `exclude`, `no_outcome_data`* (28 Dec 2026): W1946716196 (green-manure partial budget run only as a price and wage grid, no base case), W2615784705 (modelled budgets under yield and sale-date scenarios) and W2588425410 (SWAT and system-dynamics policy runs).

### adoption

One row per adoption figure or adoption driver.

| Column | What |
|---|---|
| `kind` | `rate` (how many adopt) or `driver` (what changes adoption) or `disadoption` |
| `practice` | Vocabulary code |
| `definition_used` | The paper's definition of adoption, in its words |
| `measure` | rate: `share_households`, `share_area`, `area_ha`, `number_farmers`; driver: `odds_ratio`, `marginal_effect`, `coefficient`, `percentage_points`, `elasticity`, `other` |
| `value`, `denominator` | The number as printed and what it is out of, as printed. Never calculated (a count is not turned into a share, nor a share into a count) |
| `unit` | What the number is: `percent` (32.0 = 32 %), `fraction` (a 0-1 share, 0.35), `count` (farmers or households), `ha`, `ha_per_farm` (a mean per farm), `model_estimate` (every driver row; `measure` says which estimate). A share is `percent` or `fraction` as the paper prints it; never rescaled |
| `model` | Driver rows: the model the estimate comes from: `logit` (binary logistic regression included), `probit`, `multivariate_probit`, `tobit`, `ols`, `ols_or_probit` (the paper reports both and does not say which per row), `other` (named in `note`). Empty for rates |
| `driver` | Driver only: the variable as named (for example "access to credit") |
| `significant` | Driver only: `yes`, `no`, `unstated`, with the level if given |
| `context` | `within_project`, `non_project`, `pre_project_baseline`, `national_general` |
| `ever_vs_current` | `current`, `ever`, `unstated` |
| `country`, `geography`, `year`, `sample_size` | As stated |

### carbon

One row per carbon income figure.

| Column | What |
|---|---|
| `measure` | `share_to_farmers`, `payment_per_farmer`, `payment_per_ha`, `credit_price`, `credits_issued`, `project_revenue`, `other` |
| `practice` | Vocabulary code |
| `project_name` | Where named |
| `value`, `unit` | As printed |
| `share_basis` | For shares: `gross_credit_revenue`, `net_of_project_costs`, `per_credit_fixed`, `unstated` |
| `payment_form` | `cash`, `in_kind`, `mixed`, `unstated` |
| `reporter` | `project_developer`, `independent_evaluation`, `registry`, `academic_study` |
| `country`, `year` | As stated |

### locations and sampling (paper level, from 0.4.0)

Two paper-level fields, so the data can be mapped and so a survey figure
can be read for what it represents. The rows keep `site` / `geography` as
printed; the checker copies each site's location and the paper's sampling
onto its rows in the workbooks.

**`locations`**: one entry for every distinct `site` (cost_return) and
`geography` (adoption) string the paper's rows use, with `site` spelled
exactly as on the rows.

| Field | What |
|---|---|
| `site` | The row string, character for character |
| `admin1` | First-level administrative unit (region, state, province; county in Kenya), the country's current units. Several joined by `; ` when the site string covers several |
| `admin2` | Second-level unit (zone in Ethiopia, district, LGA, sub-county). Several joined by `; `. A smaller unit printed (woreda, village, kebele) goes in `note` |
| `admin_source` | `printed` (every admin value is named in the paper) or `inferred` (at least one is not: the paper names a place, such as a town, campus or district, and its admin unit is known without doubt; `note` says which value and from what). Empty when both admin fields are empty |
| `lat`, `lon` | Decimal degrees, only when the paper prints coordinates for this one site (a single point or a station). Degrees-minutes-seconds are converted (S and W negative), the printed text in `quote`. Never looked up, estimated or averaged: a range, a bounding box or several points for one site string leave both empty, with the printed coordinates in `note` |
| `location_precision` | The finest level filled: `point` (lat/lon), `admin2`, `admin1`, `country` |
| `page`, `quote`, `note` | Where the location is printed (the coordinates when there are some, otherwise the place names). `quote` copied as in section 4 |

Never infer an admin unit from coordinates (a script can do that later),
never pick one of several places with the same name, and leave a field
empty when in doubt. Coordinates are only ever as printed.

**`sampling`**: how the farmers or households behind the paper's survey
values were chosen, from what the authors say.

| Field | What |
|---|---|
| `sample_representativeness` | `national` (the authors say the sample is nationally representative, or the data come from a national survey built to be, such as LSMS-ISA, DHS or a national agricultural sample survey) · `local` (a random, systematic or stratified random selection of the households or farmers inside a named area, so the figures represent that area; the area itself may have been chosen on purpose) · `not_representative` (the households or farmers themselves were chosen on purpose, by convenience or snowball, only adopters or lead farmers, or the authors say the sample is not representative) · `not_stated` (a survey whose selection of households is not described) · `not_applicable` (no sample of farmers or households: experiments, models, values cited from other studies) |
| `sampling_area` | `local`: the area the sample represents, as printed (for example "four kebeles of Mekane Selam district", "COBA member households, CAZ and COFAV corridors"). Empty otherwise |
| `page`, `quote`, `note` | The sentence that describes the sampling. Empty for `not_applicable` |

A paper with both a trial and a survey is coded by its survey, with the
trial named in `note`.

**Settled at the location pass of batches 1 to 9 (Namita, 5 Dec 2026)**

- *On-farm trials or monitoring on host farms*, however the hosts were
  chosen, are `not_applicable`: the values are measurements, not a sample
  of farmers. How the hosts were chosen goes in `note` (W2615085567,
  W7162433581).
- *Budgets from monitored farms or plots whose selection is not
  described* are `not_stated` (W2145920064).
- *Values taken from all adopters* (rather than a random draw) are
  `not_representative`, even when non-adopters were drawn at random
  (W4388760770).
- *Coordinates printed for a town, district or study area* are not used
  for a site inside it: lat/lon empty, the coordinates in `note`
  (W4400786464, W4405998559).
- *Coordinates with an obvious misprint* (latitude marked W, a missing
  degree sign, unclear which place they belong to) are left empty, the
  printed text in `note`; a misprint is never corrected
  (W7163375985, W2312239246, W2634180430).
- *A district the paper names for the whole study area* but never for a
  given community is `inferred` for that community, and only where it
  fits the paper's own map; where it is wrong for a sister site it is not
  applied (W4401180308).
- *Units named only in the reference list* are not filled; `note` lists
  them (W4412462870).
- *Renamed units*: keep the printed name; an inferred unit takes the name
  at the time of the study, with the renaming in `note` (Zoundweogo in
  Centre-Sud, renamed Nazinon in 2025; W2131756328). Matching to GADM is a
  later script.
- *Data from another country applied to a region*: the admin units are
  those of the row's country, the origin in `note` (W2938956934).

## 4. Provenance, on every row

| Column | What |
|---|---|
| `data_type` | Where the number comes from: `field_measured` (trial or experiment records, with observed prices), `survey_reported` (farmer recall, household survey, including means of survey budgets), `project_records` (budgets, monitoring reports), `modelled` (simulation, ex ante or bio-economic model; budgets built on measured yields but assumed prices; projections built from survey data), `secondary` (cited from another study) |
| `extraction_method` | `text`, `table`, `table_image` (a table that is only a picture in the PDF) or `figure` (read off a chart, including printed data labels) |
| `page` | The PDF page number, counting the first page of the file as 1, not the number printed on the page |
| `locator` | Enough to find it without searching: `Table 3, row "Biochar 10 t/ha", column "2019 LR"`; `Figure 2, bar "CA", 2018`; `Results, paragraph 2` |
| `quote` | The exact words, copied from the page, never retyped or tidied. For a table: the row label, the column header and the cell, as they print, separated by ` | `. For a figure or a `table_image`: the caption, and for a figure the axis label |
| `note` | Judgement calls: unit assumptions, number readings, text against table conflicts, arm naming, season names |
| `dropped` | Never set by the agent. Set only at a person's check: the reason a row is dropped (a decision against it, or its paper excluded). The row stays in the file as a record; the checker lists it on the `dropped` sheet and leaves it out of the data sheets and the counts |

Rules the checks enforce:

- The quote has to be on the page it cites. A quote that cannot be found is
  dropped.
- Every number in a `text` or `table` value has to appear in its quote.
- `figure` and `table_image` values are listed for a person to check. Read
  figures as carefully as you can (data labels, gridlines, axis ticks).
- Never calculate a value. If the paper does not print it, it is not
  extracted.
- Never guess a unit, currency, year or sample size the paper does not state:
  leave it empty and say so in `note`.

## 5. Output

One JSON file per paper, `extractions/<round>/<record_id>.json` (the 30
paper pilot is `fulltext_pilot`, under 0.1.0):

```json
{
  "record_id": "W123",
  "rules_version": "0.4.0",
  "decision": "include",
  "exclude_reason": null,
  "practices_confirmed": ["biochar"],
  "outcomes_found": ["cost_return"],
  "study_design": "experiment_on_farm",
  "countries": ["KEN"],
  "pages_read": 14,
  "supplementary": null,
  "notes": "Judgement calls for the paper as a whole.",
  "cost_return": [ { "...": "..." } ],
  "adoption": [],
  "carbon": [],
  "locations": [ { "site": "Embu, central Kenya", "admin1": "Embu", "admin2": "",
                   "admin_source": "printed", "lat": "-0.5300", "lon": "37.4500",
                   "location_precision": "point", "page": 3,
                   "quote": "...", "note": "" } ],
  "sampling": { "sample_representativeness": "not_applicable", "sampling_area": "",
                "page": "", "quote": "", "note": "" }
}
```

Then run the checks: `uv run python py/check_extraction.py --dir extractions/<round>`.

## 6. World Bank outcome list

Gross Return · Net Return · Gross Margin · Total Cost · Total Cost per Unit
Product · Total Cost per Asset · Total Cost (Unconfirmed) · Fixed Cost ·
Fixed Cost per Unit Product · Fixed Cost per Asset · Variable Cost · Variable
Cost per Unit Product · Variable Cost per Asset · Labour Cost · Labour Cost
per Unit Product · Labour Cost per Asset · Benefit Cost Ratio (GRTC) ·
Benefit Cost Ratio (GRVC) · Benefit Cost Ratio (GMVC) · Benefit Cost Ratio
(NRVC) · Benefit Cost Ratio (NRTC) · Benefit Cost Ratio (GMTC) · Benefit Cost
Ratio (Unspecified) · Cost Benefit Ratio (TCGR) · Cost Benefit Ratio (VCGR) ·
Net Present Value · Payback Period · Return on Investment · Internal Rate of
Return · Marginal Rate of Return · Return to Labour

Added in 0.2.0: **Value Cost Ratio** (value of the extra yield over the cost
of the input; record the paper's formula) · **Labour Use** (labour as a
quantity, person-days per ha; when the paper gives both days and money, take
both, the money as `Labour Cost`) · **Other (named)** (an economic return or
cost indicator that fits nothing above, with the paper's name in
`label_in_paper` and its formula in `outcome_formula`; use it sparingly, as
the list is meant to stay narrow).

Definitions: the `Outcomes` sheet of `data/wb_nbs_extraction_2022.xlsx`. A
"benefit cost ratio" whose formula the paper does not give is
`Benefit Cost Ratio (Unspecified)`, even when the numbers suggest which one
it is (say so in `note`). The paper's label never decides the outcome on its
own. Gross Margin is revenue minus variable costs; Net Return is revenue
minus total costs (2022 definitions). So a partial budget "net benefit" or a
"net profit" that subtracts only the costs that vary (fertiliser, biochar,
their labour) is a `Gross Margin` with `budget_type = partial`; it is a
`Net Return` only when fixed costs are subtracted too.

## Versions

| Version | Date | Change |
|---|---|---|
| 0.1.0 | 2026-11-16 | First version, for the 30 paper pilot |
| 0.2.0 | 2026-11-17 | cost_return rewritten from Namita's answers to the 44 gaps: 2022 practice and cost-item columns (practices from our vocabulary), `product_con`, `animals_per_rep`, `label_in_paper`, `outcome_formula`, `is_incremental`, `comparator_matches_vocab`, `scenario`, `exchange_rate`, `budget_type`, `labour_valued`, `input_production`, `feed`, `interest`, `flag`; practice columns hold the sub-practice (vocabulary `subpractices` column); paper field `supplementary`; season and aggregate year codes; no calculated values; table > figure > text; method `table_image`; outcomes Value Cost Ratio, Labour Use, Other (named) |
| 0.3.0 | 2026-11-24 | Practice register v0.2 (issue #23): `nutrient_mgmt_b` not taken forward, exclude reason `practice_out_of_scope`; `multistrata_shade_trees` renamed `shaded_perennials` and in scope (sub-practices coffee, cocoa, tea); `feed_mgmt` sub-practice `supplementation_bought_in`; biochar `feedstock` column |
| 0.3.2 | 2026-11-30 | Namita's second check of batch 1: `common_practices` column (what both arms share); be specific about the practice; factorial trials (the vocabulary practice is the contrast, other factors in `common_practices`, tillage is the practice in tillage x fertiliser and tillage x cropping system trials); only printed total labour; `ca_bundle` sub-practices `no_till` and `min_till` for tillage without retained residue; fewer ploughings and zero grazing not extracted; the study period as `measurement_year` when the value has no year of its own |
| 0.3.3 | 2026-12-01 | adoption `unit` (percent, fraction, count, ha, ha_per_farm, model_estimate) and `model` (the driver's regression model), so a value can be read without its free-text denominator; filled in batches 1 and 2 |
| 0.4.0 | 2026-12-04 | Paper-level `locations` (admin1, admin2, printed coordinates, precision, admin_source printed or inferred) and `sampling` (sample_representativeness, sampling_area), from Chun's request for mapping and for reading survey figures; filled for batches 1 to 9 by a separate pass, so their `rules_version` is unchanged |
| 0.4.1 | 2026-12-24 | Namita's person QC: model runs under alternative scenarios (sensitivity and what-if runs, unpaid carbon value) are out of scope, only a model's base case is extracted; `scenario` now names the base case only. Applied to batches 1 to 83 by dropping 1,219 rows, so their `rules_version` is unchanged |
| 0.3.1 | 2026-11-27 | Namita's answers at the check of batches 1 and 2 (section 3, after cost_return): fattening gross return, before/after changes, values not paid in cash, discounted cash flows, bought-in concentrate, unitless indices, typeset tables, and four exclusion cases; crop residue treatment stays in `feed_mgmt`; the `dropped` field, set only at a person's check |
