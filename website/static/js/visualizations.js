function toggleChart(event) {
    const headerElement = event.currentTarget;
    const container = headerElement.closest('.chart-container');
    const content = container.querySelector('.chart-content');
    const icon = headerElement.querySelector('.chart-toggle-icon');

    content.classList.toggle('open');
    icon.classList.toggle('open');
    headerElement.classList.toggle('active');
}