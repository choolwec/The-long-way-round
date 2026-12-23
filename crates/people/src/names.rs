//! Original name, vehicle and business catalogues (C14).
use lwr_core::{AreaType, Rng, VehClass};

const FIRST: [&str; 72] = [
    "Mwansa", "Chanda", "Bwalya", "Mutinta", "Luyando", "Chileshe", "Natasha", "Kabwe", "Mulenga", "Thandiwe", "Joseph", "Grace", "Precious", "Kelvin", "Memory", "Patrick", "Ruth", "Emmanuel", "Esther", "Brian", "Mercy", "Moses", "Agness", "Victor", "Charity", "Isaac", "Loveness", "Daniel", "Naomi", "Felix", "Beatrice", "Peter", "Mary", "Simon", "Janet", "Gift", "Lweendo", "Nchimunya", "Taonga", "Wezi", "Limbani", "Chimwemwe", "Kondwani", "Tamara", "Mapalo", "Temwani", "Lushomo", "Choolwe", "Musonda", "Kaluba", "Chola", "Nkandu", "Mubita", "Inonge", "Sepiso", "Namukolo", "Alick", "Dorothy", "Francis", "Hope", "George", "Irene", "Kennedy", "Lydia", "Martin", "Nancy", "Oscar", "Rhoda", "Stephen", "Violet", "Wilson", "Zelipa",
];
const LAST: [&str; 64] = [
    "Banda", "Phiri", "Mwale", "Tembo", "Zulu", "Mumba", "Mulenga", "Bwalya", "Chanda", "Musonda", "Mutale", "Kunda", "Ngoma", "Sakala", "Lungu", "Daka", "Mbewe", "Njovu", "Moyo", "Nyirenda", "Simukonda", "Hamweene", "Muleya", "Mudenda", "Hachilala", "Siame", "Sinkala", "Simwanza", "Kabwe", "Chileshe", "Kapembwa", "Mwape", "Chola", "Kasonde", "Lubinda", "Mubita", "Sitali", "Nalumango", "Imasiku", "Akapelwa", "Kalaba", "Katongo", "Chisenga", "Mwila", "Nkhoma", "Soko", "Jere", "Miti", "Gondwe", "Mhango", "Cheelo", "Haamoonga", "Moonga", "Syamujaye", "Chibwe", "Kaoma", "Kangwa", "Lombe", "Makasa", "Ngosa", "Pwele", "Sampa", "Yamba", "Zimba",
];
pub fn first(r: &mut Rng) -> &'static str {
    r.pick(&FIRST)
}
pub fn last(r: &mut Rng) -> &'static str {
    r.pick(&LAST)
}

/// Make and model from an original catalogue.
pub fn model(c: VehClass, r: &mut Rng) -> &'static str {
    let list: &[&str] = match c {
        VehClass::Car => &["Kestrel Lina", "Kestrel Vanta", "Moru Pico", "Moru Astra Nine", "Hondwe Fitline", "Hondwe Ridge", "Toro Corolle", "Toro Prado Sky", "Nyati Duro", "Nyati Trek 4", "Veldt Sedan", "Sable GT"],
        VehClass::Van => &["Toro Haul", "Moru Cargo", "Kestrel Carrier", "Nyati Box"],
        VehClass::Lorry => &["Lechwe 18T", "Lechwe Interlink", "Hartman Roadmaster", "Copperline Tipper"],
        VehClass::Motorbike => &["Jumo 125", "Jumo Boxer", "Swift Trail 200"],
        VehClass::Bus => &["Marula City 70", "Marula Metro"],
        VehClass::Minibus => &["Toro Hias 15", "Rosa Mini 22"],
        VehClass::Taxi => &["Hondwe Fitline", "Toro Corolle", "Moru Pico"],
        VehClass::Emergency => &["Lechwe Rescue", "Toro Ambulance", "Lechwe Pumper"],
        VehClass::Recovery => &["Hartman Recovery"],
    };
    r.pick(list)
}
pub const COLOURS: [(&str, [u8; 3]); 10] = [
    ("white", [232, 232, 228]), ("silver", [176, 180, 184]), ("grey", [98, 102, 108]), ("black", [32, 33, 37]), ("blue", [42, 82, 146]), ("red", [168, 38, 34]), ("green", [44, 98, 66]), ("beige", [196, 180, 148]), ("maroon", [98, 28, 38]), ("yellow", [222, 176, 44]),
];
/// Index into COLOURS; common colours are common.
pub fn colour(c: VehClass, seed: u64) -> usize {
    let mut r = Rng::new(seed ^ 0xc0);
    match c {
        VehClass::Minibus | VehClass::Taxi => 4,
        VehClass::Bus => 6,
        VehClass::Emergency => 0,
        VehClass::Recovery => 9,
        _ => r.weighted(&[30.0, 20.0, 14.0, 10.0, 9.0, 6.0, 3.0, 4.0, 2.0, 2.0]),
    }
}
pub fn business(kind: AreaType, seed: u64) -> String {
    let mut r = Rng::new(seed ^ 0xb15);
    let owner = r.pick(&LAST);
    let what: &[&str] = match kind {
        AreaType::Industry => &["Steel", "Cement Products", "Milling", "Transport", "Timber", "Plastics", "Cold Storage", "Engineering"],
        AreaType::Commercial => &["Traders", "Hardware", "Pharmacy", "Supermarket", "Electronics", "Insurance", "Chambers", "Fashions", "Bakery", "Furniture"],
        AreaType::Escarpment => &["Lodge", "Curios", "Tours", "Restaurant"],
        _ => &["Grocery", "Salon", "Tuck Shop", "Repairs", "Farm"],
    };
    let lead = ["", "", "New ", "Royal ", "United "][r.below(5)];
    format!("{lead}{owner} {}", r.pick(what))
}
/// What a tanker carries.
pub const LIQUIDS: [&str; 5] = ["petrol", "diesel", "cooking oil", "fresh milk", "drinking water"];
pub fn load(kind: AreaType, r: &mut Rng) -> &'static str {
    match kind {
        AreaType::Industry => r.pick(&["steel bar", "cement", "maize meal", "bricks", "machine parts", "timber"]),
        AreaType::Commercial => r.pick(&["groceries", "furniture", "bottled drinks", "clothing", "office supplies"]),
        _ => r.pick(&["farm produce", "fertiliser", "parcels", "building sand"]),
    }
}
