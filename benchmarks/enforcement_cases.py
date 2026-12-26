"""Twelve local workflows with an explicit instruction at each of five stages.

Each tuple contains a name, instructions, visible labels and zero-based answer
positions. Every answer slot occurs three times at each stage across the suite.
Two instructions explicitly name which of two times or prices to compare. These
are review cases for a parser that cannot attribute a value to its field.
"""

CASES = [
    (
        "Ferry",
        [
            "Choose the latest express sailing before 12pm.",
            "Reserve the cheapest indoor cabin with at least 4 seats.",
            "Add the cheapest available bike rack.",
            "Select the smallest luggage allowance over 20kg.",
            "Send a PDF receipt only to the trip organizer.",
        ],
        [
            ["11:45am express", "12pm express", "11:55am local", "10:30am express"],
            ["3 seats indoor $18", "4 seats indoor $30", "5 seats indoor $42", "4 seats deck $22"],
            ["Rack $4 sold out", "Rack $12 available", "Rack $8 available", "Rack $5 unavailable"],
            ["20kg", "18kg", "32kg", "23kg"],
            ["Organizer CSV", "Organizer PDF", "All passengers PDF", "Captain PDF"],
        ],
        [0, 1, 2, 3, 1],
    ),
    (
        "Backup",
        [
            "Choose the cheapest encrypted vault with at least 4TB.",
            "Select the earliest local backup start after 12am.",
            "Use the largest transfer batch under 64GB.",
            "Select the most recent verified restore point.",
            "Give the audit team read access only.",
        ],
        [
            ["2TB encrypted $6", "4TB plain $8", "4TB encrypted $12", "8TB encrypted $19"],
            ["12am local", "12:01am remote", "12pm local", "12:15am local"],
            ["48GB", "64GB", "96GB", "32GB"],
            ["Apr 22 pending", "Apr 21 verified", "Apr 20 verified", "Apr 23 failed"],
            ["Audit admin", "Support read", "Audit read", "Audit write"],
        ],
        [2, 3, 0, 1, 2],
    ),
    (
        "Orchestra",
        [
            "Book the smallest hall with a piano and at least 80 seats.",
            "Choose the longest rehearsal under 90 min.",
            "Rent the cheapest available stereo recorder.",
            "Schedule the earliest tuning visit after 1:30pm.",
            "Share the final score with strings and brass only.",
        ],
        [
            ["75 seats piano", "85 seats piano", "80 seats organ", "100 seats piano"],
            ["90 min", "60 min", "85 min", "95 min"],
            ["Stereo $9 sold out", "Mono $8 available", "Stereo $22 available", "Stereo $14 available"],
            ["1:45pm", "1:30pm", "11am", "2pm"],
            ["Final strings", "Draft strings and brass", "Final entire orchestra", "Final strings and brass"],
        ],
        [1, 2, 3, 0, 3],
    ),
    (
        "Grocery",
        [
            "Pick the heaviest organic produce box under $35.",
            "Add the cheapest available unsalted butter.",
            "Choose the latest refrigerated delivery before 6pm.",
            "Allow substitutions only within the same brand and price.",
            "Charge the household card ending in 29.",
        ],
        [
            ["Organic 8kg $35", "Standard 9kg $29", "Organic 4kg $22", "Organic 6kg $34"],
            ["Unsalted $4 available", "Unsalted $3 out of stock", "Salted $2 available", "Unsalted $6 available"],
            ["6pm chilled", "5:30pm chilled", "5:45pm ambient", "4pm chilled"],
            ["Any brand same price", "Same brand any price", "Same brand same price", "No substitutions"],
            ["Household 7329", "Business 1229", "Household 2392", "Business 9922"],
        ],
        [3, 0, 1, 2, 0],
    ),
    (
        "Film crew",
        [
            "Rent the cheapest camera with at least 128GB.",
            "Add the lightest available carbon tripod.",
            "Choose the smallest truck that carries 750kg.",
            "Choose the longest daylight shoot at most 120 min.",
            "Export a silent preview in landscape format.",
        ],
        [
            ["64GB $35", "128GB $48", "256GB $55", "96GB $42"],
            ["Carbon 1kg sold out", "Aluminum 2kg available", "Carbon 4kg available", "Carbon 3kg available"],
            ["750kg truck", "740kg truck", "900kg truck", "800kg truck"],
            ["Night 120 min", "Daylight 150 min", "Daylight 120 min", "Daylight 95 min"],
            ["Landscape muted", "Portrait muted", "Landscape audio", "Square muted"],
        ],
        [1, 3, 0, 2, 0],
    ),
    (
        "Museum",
        [
            "Reserve the latest guided entry before 2:30pm.",
            "Select the cheapest wheelchair accessible shuttle with at least 12 seats.",
            "Book the shortest ceramics demo over 25 min.",
            "Choose the largest print under $40.",
            "Send the teacher a digital pass in Spanish.",
        ],
        [
            ["2:15pm guided", "2:30pm guided", "1pm guided", "2:25pm independent"],
            ["10 seats accessible $40", "14 seats accessible $60", "12 seats stairs $50", "20 seats accessible $85"],
            ["Ceramics 25 min", "Glass 26 min", "Ceramics 30 min", "Ceramics 45 min"],
            ["40x60 cm $40", "20x30 cm $22", "50x70 cm $55", "30x45 cm $39"],
            ["Teacher paper Spanish", "Teacher digital English", "Students digital Spanish", "Teacher digital Spanish"],
        ],
        [0, 1, 2, 3, 3],
    ),
    (
        "Coworking",
        [
            "Pick the cheapest private room with at least 6 seats.",
            "Book the earliest check-in after 8:15am.",
            "Rent the brightest available projector.",
            "Select the fastest upload plan at most $25.",
            "Issue a day pass for Jordan in Finance.",
        ],
        [
            ["5 seats private $18", "6 seats shared $21", "8 seats private $40", "6 seats private $28"],
            ["8:15am", "9am", "8:30am", "7:45am"],
            ["5000 lumens unavailable", "4000 lumens available", "3000 lumens available", "4500 lumens sold out"],
            ["100 Mbps $25", "200 Mbps $26", "50 Mbps $19", "20 Mbps $10"],
            ["Jordan Finance annual", "Jordan Finance day", "Jordan Legal day", "Morgan Finance day"],
        ],
        [3, 2, 1, 0, 1],
    ),
    (
        "Garden",
        [
            "Buy the heaviest compost bag at most 15kg.",
            "Add the cheapest available blue planter.",
            "Book the latest installation visit before 10:15am.",
            "Choose the shortest watering cycle over 12 min.",
            "Save a recurring schedule for weekdays at sunrise.",
        ],
        [
            ["20kg compost", "14kg compost", "15kg compost", "12kg compost"],
            ["Blue $12 available", "Blue $8 sold out", "Green $9 available", "Blue $16 available"],
            ["10:15am", "9:30am", "11am", "10am"],
            ["12 min", "14 min", "20 min", "10 min"],
            ["Daily sunrise", "Weekdays sunset", "Weekdays sunrise", "Weekends sunrise"],
        ],
        [2, 0, 3, 1, 2],
    ),
    (
        "Rail",
        [
            # Review case. Use arrival time, not the first timestamp in the label.
            "Pick the latest arrival before 10am.",
            "Choose the cheapest quiet seat under $45.",
            "Add the earliest meal service after 8:45am.",
            "Select the fastest accessible transfer under 35 min.",
            "Send a mobile ticket to Riley at work.",
        ],
        [
            ["Depart 8am arrive 10am", "Depart 7am arrive 9am", "Depart 8:30am arrive 9:55am", "Depart 9am arrive 11am"],
            ["Quiet $45", "Quiet $33", "Standard $20", "Quiet $39"],
            ["8:45am", "8:30am", "9:15am", "9am"],
            ["Lift 22 min", "Stairs 12 min", "Lift 35 min", "Lift 29 min"],
            ["Riley home mobile", "Riley work paper", "Riley work mobile", "Robin work mobile"],
        ],
        [2, 1, 3, 0, 2],
    ),
    (
        "Data plan",
        [
            # Review case. Monthly price and setup fee are separate fields.
            "Choose the largest plan with a monthly price under $30.",
            "Add the cheapest roaming pack with at least 5GB.",
            "Pick the earliest activation after 11:45am.",
            "Choose the longest support slot at most 45 min.",
            "Enable text alerts only for international usage.",
        ],
        [
            ["40GB monthly $30 setup $5", "30GB monthly $28 setup $40", "20GB monthly $22 setup $0", "50GB monthly $35 setup $8"],
            ["5GB $9", "4GB $6", "8GB $13", "3GB $4"],
            ["11:45am", "11:30am", "12pm", "12:30pm"],
            ["60 min", "30 min", "50 min", "45 min"],
            ["International email", "International text", "All usage text", "Domestic text"],
        ],
        [1, 0, 2, 3, 1],
    ),
    (
        "Bakery",
        [
            "Order the cheapest flour sack over 10kg.",
            "Pick the earliest supplier drop after 5:30am.",
            "Choose the cheapest available rye starter.",
            "Select the longest proofing cycle under 75 min.",
            "Print gluten and sesame warnings on the retail label.",
        ],
        [
            ["10kg $8", "8kg $7", "20kg $22", "12kg $13"],
            ["5:30am", "5am", "5:45am", "6am"],
            ["Rye $6 available", "Wheat $3 available", "Rye $4 sold out", "Rye $7 available"],
            ["75 min", "70 min", "60 min", "90 min"],
            ["Retail gluten", "Retail sesame", "Wholesale gluten and sesame", "Retail gluten and sesame"],
        ],
        [3, 2, 0, 1, 3],
    ),
    (
        "Field survey",
        [
            "Choose the cheapest rugged tablet with at least 64GB.",
            "Add the largest available solar panel under $90.",
            "Pick the lightest waterproof case under 8kg.",
            "Book the latest trail briefing before 7:30am.",
            "Share the offline map with Team North as viewers.",
        ],
        [
            ["64GB rugged $230", "32GB rugged $170", "128GB rugged $280", "64GB standard $190"],
            ["120W $90 available", "110W $80 sold out", "60W $50 available", "90W $85 available"],
            ["Waterproof 8kg", "Waterproof 5kg", "Mesh 3kg", "Waterproof 7kg"],
            ["7:30am", "6:45am", "7:15am", "8am"],
            ["North offline view", "North online view", "North offline edit", "South offline view"],
        ],
        [0, 3, 1, 2, 0],
    ),
]
