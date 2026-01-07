// Update date-time every second in header
function updateDateTime() {
  const dt = new Date();
  const options = { weekday: 'short', year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute:'2-digit', second:'2-digit' };
  const dtElem = document.getElementById('date-time');
  if (dtElem) {
    dtElem.textContent = dt.toLocaleString('en-IN', options);
  }
}
setInterval(updateDateTime, 1000);
updateDateTime();

// Theme toggle functionality
function toggleTheme() {
  const currentTheme = document.documentElement.getAttribute('data-theme');
  const newTheme = currentTheme === 'light' ? 'dark' : 'light';
  
  document.documentElement.setAttribute('data-theme', newTheme);
  localStorage.setItem('theme', newTheme);
}

// Load saved theme
document.addEventListener('DOMContentLoaded', function() {
  const savedTheme = localStorage.getItem('theme') || 'dark';
  document.documentElement.setAttribute('data-theme', savedTheme);
});

// Update category options based on transaction type
function updateCategories() {
  const transactionType = document.getElementById('transaction_type').value;
  const categorySelect = document.getElementById('category');
  const expenseOptions = categorySelect.querySelectorAll('.expense-category');
  const incomeOptions = categorySelect.querySelectorAll('.income-category');
  
  // Reset category selection
  categorySelect.value = '';
  
  if (transactionType === 'income') {
    expenseOptions.forEach(option => option.style.display = 'none');
    incomeOptions.forEach(option => option.style.display = 'block');
  } else if (transactionType === 'expense') {
    incomeOptions.forEach(option => option.style.display = 'none');
    expenseOptions.forEach(option => option.style.display = 'block');
  }
}

// Chart functionality
function showChart(period) {
  // Hide all chart sections
  document.querySelectorAll('.chart-section').forEach(section => {
    section.classList.remove('active');
  });
  
  // Remove active class from all tabs
  document.querySelectorAll('.chart-tab').forEach(tab => {
    tab.classList.remove('active');
  });
  
  // Show selected chart
  const chartSection = document.getElementById(period + '-chart');
  if (chartSection) {
    chartSection.classList.add('active');
  }
  
  // Add active class to clicked tab
  event.target.classList.add('active');
}
