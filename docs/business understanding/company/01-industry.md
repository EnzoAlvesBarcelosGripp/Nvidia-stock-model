# Semiconductors industry

## Summary

- [Formal classification](#formal-classification)
- [What semiconductors are](#what-semiconductors-are)
    - [Definition](#definition)
    - [How this technology works](#how-this-technology-works)
    - [Benefits](#benefits)
- [Industry structure](#industry-structure)
    - [The stages of the value chain](#the-stages-of-the-value-chain)
    - [Business models](#business-models)
    - [Where the industry is concentrated](#where-the-industry-is-concentrated)
- [Market size and cycles](#market-size-and-cycles)
    - [Market size](#market-size)
    - [Segments](#segments)
    - [Cycles](#cycles)
- [Trends](#trends)
- [Where NVIDIA fits](#where-nvidia-fits)
- [Sources](#sources)
## Formal classification

According to [Yahoo Finance](https://finance.yahoo.com/quote/NVDA/profile/) and some other sources, NVIDIA's sector is listed as *Technology* and its industry as *Semiconductors*. Providers use different classification systems: for example, Fidelity lists the sector as *Information Technology*.

## What semiconductors are

### Definition

According to the [SIA (Semiconductor Industry Association)](https://www.semiconductors.org/semiconductors-101/what-are-semiconductors/):

> *Semiconductors* are the chips that power modern electronics. Virtually all electronic devices – smartphones, PCs, medical devices, defense systems, data centers, and countless others – contain semiconductors that enable them to process and store information, deliver power, and condition signal. In short, semiconductors are the building blocks of modern technology and the global digital economy.

*Semiconductors* are called that because of their material properties:

* **Middle ground properties:** Semiconductors fall between conductors (allowing free flow of electricity) and insulators (blocking electricity).
* **Customizability:** Engineers can modify their electrical properties through doping, enabling precise control of current flow.
* **Versatility:** They perform functions like switching, amplifying, and processing electrical signals.

### How this technology works

* Basically, most *semiconductors* are made of crystals because of their atomic structure, but in their natural form crystals (such as silicon) are not 100% fit to work in chips (their conductivity is too low and cannot be controlled). To solve this, a process called *doping* is used.
    * *Doping* consists of adding a controlled amount of impurity atoms to the crystal to modify its electrical properties (**middle ground properties**). These atoms are called dopants. With them, engineers can make the semiconductor more or less conductive.

* *Semiconductor* devices are electronic components that exploit the above properties to control the flow of electric current. The most popular is the transistor, which is very common in modern electronics, such as:
    * Computers.
    * Microprocessors.
    * Cars.

### Benefits

* Because of their small size (nanometer scale), *semiconductors* (especially transistors) can be combined by the billions in a compact space.
* They are extremely efficient compared to other options (vacuum tubes).
* They are highly reliable.
* They process faster.

## Industry structure

*Data as of December 2026. Market shares come from market research firms and change every quarter.*

### The stages of the value chain

In a simplified view, chips are made in three steps: **design**, **wafer fabrication**, and **assembly, testing and packaging (ATP)**. 

* **Design.** Engineers define what the chip must do, plan its architecture and validate the design with a test bench. It needs little physical investment compared with the other stages, but a 2021 BCG/SIA study (cited by the OECD) estimates that it accounts for about half of the value added in the chain. Design relies on *EDA* (electronic design automation) software, which is needed to manage billions of transistors, and on reusable *IP blocks*, such as compute cores and communication interfaces, which are often licensed from other companies. Together, these two inputs account for only about 4% of the value added.
* **Wafer fabrication.** A silicon ingot is sliced into wafers, which are polished. Each chip layer then goes through a cycle of deposition, photoresist application, lithography, etching and ion implantation (the step where dopants are added). It is one of the most complex and expensive manufacturing processes, and it requires hundreds of inputs.
* **Assembly, testing and packaging (ATP, or "back end").** The processed wafer is cut into individual dies, which are packaged and tested to become the final chip used in electronic products.

### Business models

* **IDM (integrated device manufacturer):** does everything in-house, from design to packaging. Examples: Intel, Samsung, Texas Instruments, Micron.
* **Fabless:** only designs chips and outsources manufacturing. Examples: NVIDIA, Qualcomm, AMD, Broadcom.
* **Foundry:** manufactures chips for other companies on a contract basis. Examples: TSMC, GlobalFoundries, UMC.
* **OSAT (outsourced semiconductor assembly and test):** third-party companies that provide ATP services to fabless firms, IDMs and others.


### Where the industry is concentrated

| Link in the chain | Who | Concentration (as of Q3 2026 unless noted) |
|---|---|---|
| Design software (EDA) | Synopsys, Cadence, Siemens EDA | The three together hold more than 85% of the market |
| Lithography equipment | ASML | Sole supplier of the EUV machines needed for the most advanced chips |
| Wafer fabrication (foundry) | TSMC; Samsung Foundry is second | TSMC reached a record 74% of global foundry revenue, up from about 70% in 2025; Samsung has about 5% |
| Advanced packaging | TSMC (CoWoS) and OSATs such as ASE, Amkor, SPIL and Powertech | Capacity shortage in 2.5D/3D packaging persisted in 2026; TrendForce expects it to ease slightly by 2027 |
| High-bandwidth memory (HBM) | SK hynix, Samsung, Micron | Revenue share of 44%, 35% and 21%, respectively |

* TSMC is also commonly estimated to produce more than 90% of the most advanced (leading-edge) chips. This is an estimate, and it varies by source and definition. The foundry share above refers only to the contract manufacturing market, not to all chips made worldwide.
* *HBM* is stacked memory that sits next to AI processors such as NVIDIA's.


## Market size and cycles

*Data as of December 2026. Figures are sales revenue in US dollars, so they also reflect price changes, not only the number of chips shipped. 2026 and 2027 are forecasts from WSTS (World Semiconductor Trade Statistics).*

### Market size

* **2025:** record sales of $795.6 billion.
* **Forecast:** sales more than double to $1.8 trillion in 2026, then grow a further 44.1% to about $2.6 trillion in 2027.

### Segments

| Segment | 2025 sales | Outlook |
|---|---|---|
| Logic | $299.5 billion (largest in 2025) | $464 billion in 2026 (+55%); approaching $700 billion in 2027 (+49%) |
| Memory | $230.0 billion | More than $1 trillion in 2026 (about +345%); more than $1.5 trillion in 2027 (+50%) |
| Analog, micro, discrete, optoelectronics, sensors | Each smaller than memory | Growth of about 1% to 27% in 2026 and 7% to 33% in 2027 |

* If the forecast holds, memory becomes the largest segment in 2026, ahead of logic.
* NVIDIA's GPUs and AI accelerators belong to *logic*, which was about 38% of the market in 2025.

### Cycles

* **A cyclical industry:** TechInsights counts 14 downturns since 1963, about one every 4.4 years, with an average sales drop of about 8%.
* **Latest downturn:** 2023 was the seventh since 1990, with sales down about 9%. Memory is the biggest swing factor: it fell 31% that year.
* **Why it happens:** fabs take years and billions of dollars to build, while demand can shift within a quarter. A leading-edge fab costs over $20 billion and takes 3 to 4 years to produce its first wafer. This mismatch can create shortages followed by overcapacity.
* **Current cycle:** an AI-driven boom. The five largest hyperscalers are projected to spend $660 to $690 billion on capex in 2026.

## Sources

* [Yahoo Finance](https://finance.yahoo.com/quote/NVDA/profile/)
* [Fidelity, NVDA summary](https://digital.fidelity.com/prgw/digital/research/quote/dashboard/summary?symbol=NVDA)
* [SIA (Semiconductor Industry Association)](https://www.semiconductors.org/)
* [IBM, What is a semiconductor?](https://www.ibm.com/br-pt/think/topics/semiconductors)
* [Dataquest India, WSTS Autumn 2026 forecast](https://www.dqindia.com/semiconductors/global-semiconductor-market-more-than-doubles-to-18t-in-2026-projected-to-reach-26t-in-2027-12859593)
* [TechInsights, Cyclical History of the Semiconductor Industry](https://www.techinsights.com/blog/chip-insiderr-cyclical-history-semiconductor-industry)
* [Deloitte, 2024 semiconductor industry outlook](https://www.deloitte.com/us/en/industries/tmt/articles/semiconductor-industry-outlook.html)
* [Supply Chain Management Review, Lead time economics](https://www.scmr.com/article/lead-time-economics-what-semiconductor-supply-chains-reveal-about-strategic-planning)
* [WSTS, Autumn 2026 forecast](https://www.wsts.org/76/Global-Semiconductor-Market-More-Than-Doubles-to-18T-in-2026-Projected-to-Reach-26T-in-2027)