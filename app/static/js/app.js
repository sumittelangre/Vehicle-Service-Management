// Ask for confirmation before submitting a form that has data-confirm="message"
document.addEventListener("submit", function (event) {
  const message = event.target.dataset.confirm;
  if (message && !window.confirm(message)) {
    event.preventDefault();
  }
});

// Show the registration number in capital letters while typing
const registrationInput = document.getElementById("registration_number");
if (registrationInput) {
  registrationInput.addEventListener("input", function () {
    registrationInput.value = registrationInput.value.toUpperCase();
  });
}

// Buttons with data-print open the browser print dialog
document.addEventListener("click", function (event) {
  if (event.target.closest("[data-print]")) {
    window.print();
  }
});