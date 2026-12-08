import '@testing-library/jest-dom/vitest'

// jsdom tidak mengimplementasikan scrollIntoView.
if (!Element.prototype.scrollIntoView) {
  Element.prototype.scrollIntoView = () => {}
}
