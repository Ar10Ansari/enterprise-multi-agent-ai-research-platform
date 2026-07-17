/**
 * PDF/Print layout utility triggers standard system print.
 * Custom print styling is embedded in global CSS for clean report presentation without sidebar/headers.
 */
export const exportReportToPdf = (title: string) => {
  // Save original page title
  const originalTitle = document.title;
  
  // Set window title to report query to name file nicely
  document.title = `Deep Research Report - ${title.slice(0, 40)}`;
  
  // Trigger standard window print
  window.print();
  
  // Restore title
  document.title = originalTitle;
};
