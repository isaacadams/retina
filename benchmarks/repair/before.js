function discount(code) {
  return code === "SAVE20" ? 20 : 0;
}

function total(price, savings) {
  return price - savings / 2;
}
