I need your help to design a few simulations to identify the best strategy for a game.

The goal of this game is to build various buildings to maximize the total action points generated during a 11 days period, starting on a Thursday 8am and ending at 8am on the second Monday after, while making sure to have enough resources to build a cannon camp and train 200 cannon at the end of day 5, and increase red fighting boost to 1000% on day 9\.

In order to achieve this goal, I need to find the most optimized building plan to quickly ramp up coin, supply and alloy production, this will enable me to generate goods to expand the buildable area and  build more efficient buildings.

You start with a 20x12 tiles buildable area  with a town hall (size 7x6) placed on it, you have an initial resources of :  
32 goods of each 5 types,  280,000 Quantum Coins, 155,000 Quantum Supplies, 0 shards,  0 Alloys and 800% fighting boost, by default you’re generating 7300 action points per hour. The size of the buildable area can be expanded later on using goods.

Town hall has a fixed production of 50000 coins, 50000 supplies and 15 alloys once every 12 hours, its production cannot be boosted.

There are 6 types of buildable buildings: residential, supply, goods, military, cultural building and decorations. Each building cost different amounts of resources and  time to build. Demolishing a building will return 25% of the construction cost to you. Town hall cannot be demolished.

1. ### Residential buildings.

Once completed, residential buildings provide population, and produce coins and alloys for collection once every 12 hours, some of residential buildings also provide a fixed percentage  boost of coin production.   
The total population provided by residential buildings equals the total demand of euphoria in your town. Details on euphoria’s effect on production can be found under the cultural building section later on.

| Residential building Name | Size | Building cost Coins | Building cost Supplies | Building cost alloys | Construction cost time | Provides Population | Produce Coins | Produce alloys | Boost Coins production |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| Multistorey House | 2x2 | 10,000 | \- | \- | 5s | 70 | 12,500 | 10 | \- |
| Frame House | 2x2 | 30,000 | 50,000 | 200 | 1h | 110 | 25,000 | 75 | \- |
| Clapboard House | 2x2 | 210,000 | 200,000 | 1,000 | 10h | 150 | 130,000 | 250 | \- |
| Mansion | 2x2 | 14,000 | \- | \- | 5s | 60 | 7,500 | 10 | 10% |
| Brownstone House | 2x2 | 42,000 | 60,000 | 200 | 1h | 90 | 15,000 | 75 | 10% |
| Town House | 2x2 | 294,000 | 240,000 | 1,000 | 10h | 130 | 78,000 | 250 | 10% |
| Estate House | 2x2 | 16,000 | \- | \- | 5s | 50 | 3,750 | 10 | 20% |
| Apartment House | 2x2 | 48,000 | 70,000 | 200 | 1h | 80 | 7,500 | 75 | 20% |
| Manor | 2x2 | 336,000 | 280,000 | 1,000 | 10h | 110 | 39,000 | 250 | 20% |

2. ### Supply buildings 

Supply buildings cost population and other resources to build, once completed, they will produce supplies and alloys for collection once every 12 hours, some of Supply buildings also provide a fixed percentage  boost of supply production.

| Supply building Name | Size | building cost Coins | building cost Supplies | building cost alloys | building cost Population | Building Construction time | produce Supplies | produce alloys | provide Supplies production boost |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| Tannery | 3x3 | 12,000 | \- | \- | 30 | 5s | 12,000 | 10 | \- |
| Shoemaker | 3x3 | 36,000 | 50,000 | 200 | 60 | 1h | 24,000 | 75 | \- |
| Bakery | 4x3 | 84,000 | 100,000 | 1,000 | 120 | 10h | 60,000 | 250 | \- |
| Farm | 4x5 | 16,800 | \- | \- | 30 | 5s | 7,200 | 10 | 10% |
| Alchemist | 3x2 | 50,400 | 60,000 | 200 | 60 | 1h | 14,400 | 75 | 10% |
| Windmill | 3x4 | 117,600 | 120,000 | 1,000 | 120 | 10h | 36,000 | 250 | 10% |
| Brewery | 3x3 | 19,200 | \- | \- | 30 | 5s | 4,800 | 10 | 20% |
| Spice Trader | 3x3 | 57,600 | 70,000 | 200 | 60 | 1h | 9,600 | 75 | 20% |
| Cooperage | 3x4 | 134,400 | 140,000 | 1,000 | 120 | 10h | 24,000 | 250 | 20% |

3. ### Cultural buildings

Cultural buildings are the most important building in this game, it’s the only building  source of generating additional action points per hour and adding euphoria. Action point effects start when cultural buildings are placed, but euphoria effects only start when the construction is finished. 

| Building Name | Size | Building cost Coins | Building cost Supplies | Building cost Alloy | Building Construction time | Provide Euphoria | Generate addition action point per hour |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| Marketplace | 3x3 | 12,000 | 0 | 0 | 5s | 125 | 50 |
| Gallows | 2x2 | 36,000 | 36,000 | 100 | 1h | 250 | 60 |
| Pillory | 2x2 | 120,000 | 120,000 | 500 | 10h | 750 | 120 |
| Church | 3x3 | 16,800 | 0 | 0 | 5s | 160 | 50 |
| Printer | 3x3 | 50,400 | 43,200 | 100 | 1h | 375 | 130 |
| Doctor | 3x3 | 168,000 | 144,000 | 500 | 10h | 1,125 | 260 |
| Palace | 4x4 | 19,200 | 0 | 0 | 5s | 225 | 90 |
| Library | 4x4 | 57,600 | 50,400 | 100 | 1h | 500 | 200 |
| Cartographer | 3x2 | 192,000 | 168,000 | 500 | 10h | 900 | 180 |

Euphoria affect the production of residential and supply buildings with the following rules:

| Euphoria state | Provided Euphoria to Demand Euphoria Ratio | Production modifier |
| :---- | :---- | ----- |
| Rebelling | Below 20% | 0.2 |
| Unruly | Between 21% and 60% | 0.6 |
| Unhappy | Between 61% and 80% | 0.8 |
| Neutral | Between 81% and 120% | 1 |
| Content | Between 121% and 140% | 1.1 |
| Happy | Between 141% and 200% | 1.2 |
| Enthusiastic | Greater than 200% | 1.5 |

Note the production modifiers only get applied at the time of collections, so there’s no need to build all the cultural buildings at the same time as the residential and supply buildings. For example, you’ll get a lot more coin and alloy collection if you place down only multistory houses on the map at the beginning, wait for collection time, collect and sell some multistory houses and replace them with church, wait for 5 seconds so church is complete to provide euphoria, and collect and sell some more multistory houses to building church, repeat this until euphoria reaches \>=200% and collect the rest.  
 

4. ### Goods building

 There are 5  types of  Goods buildings, each one produces a specific kind of goods. All goods buildings  cost the same amount of resource (100 population, 45000 coins, 22500 supplies and 200 alloy)  and time(1 hour) to build, but the building size are different.  Once the building construction is completed, creating goods from a goods building cost further coins and supplies. Goods are created instantly.

| Goods building Name | Size | can generate goods |
| :---- | :---- | :---- |
| Beekeeper | 3x3 | honey |
| Copper Foundry | 4x3 | copper |
| Brickworks | 4x3 | brick |
| Ropery | 3x2 | rope |
| Gunpowder Manufactory | 3x3 | gunpowder |

Goods generation cost: goods unit cost is the same for all type of goods, but the more you create in the same batch, the cheaper the unit cost becomes:

| Goods created in each batch  | Cost Coins | Cost Supplies |
| :---- | :---- | :---- |
| 2 goods | 10,000 | 8,000 |
| 6 goods | 27,000 | 21,600 |
| 12 goods | 48,000 | 38,400 |
| 20 goods | 70,000 | 56,000 |

The reason to create goods is because goods can be used to purchase more buildable area, effectively expanding your map. Each buildable area expansion contains 4x4 tiles and must be connected to your existing map. The first expansion cost 30 goods, the second cost 60 goods, the third cost 90 goods, the fourth cost 120 goods, each additional expansion cost an additional 30 goods than the previous one.

Military building: The only military building we need is the cannon camp, and we only need it at the end of  Day 5 to produce 200 cannons, then we can demolish it.  
Cannon camp has a size of 3x4, construction cost is 100 population, 75000 coins, 37500 supplies and 1000 alloy, construction time is 10 hours. The cost of producing 200 cannons once the cannon camp is completed is 980000 coins and 840000 supplies.

Decorations: Decorations are buildings that provide fighting boosts. For simplicity, I’ll only be using Signposts as my decorations, and I only need to build decorations starting from day 9, ideally adding 7 signposts on day 9, and another 7 signposts on day 10\. Each signpost costs 75000 coins, 62500 supplies and 200 alloys, and provides 15% fighting boosts. Decorations are constructed instantly.

A few things to consider when figuring out this optimized building plan:  
1\. What’s the optimized map expansions to add to the buildable area?  
2\. What’s the best building of each type to place at a given time. Note for residential and supply buildings, it might be better to have a mix of buildings that has a large base output but 0% production boost and buildings that has a small base output and 20% production boost in a 1:1 ratio to achieve the largest output overall, for example 4 Tannery \+4 Brewery give a better yield than8 Tanneries.

## Simulation assumptions (agreed)
- Time model uses 1-hour steps; 5s build time is treated as instant within the hour.
- Unlimited build concurrency (no builder cap).
- Expansions require a single goods type; expansion placement must respect map adjacency (not just total tiles).
- Objective metric is total AP generated over the entire 11-day period, plus checkpoint pass/fail.
- Production modifier applies directly (e.g., 0.8 => base * 0.8; boosts are separate multipliers).
- Population is reserved/consumed at build start.
- Checkpoints:
  - 200 cannons by Day 6 at 8am (t = 5*24 + 0).
  - 7 signposts by Day 9 at 8am.
  - 14 signposts by Day 10 at 8am.
