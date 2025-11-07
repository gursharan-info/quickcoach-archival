from playwright.sync_api import sync_playwright
from utils import write_to_csv, write_to_xlsx, ensure_output_folder, timestamp, safe_filename
import re
import csv

def get_program_title(page):
    # Strategy 1: Look for exact "Day X" patterns in text

    try:
        # Get all text content from the page
        page_text = page.evaluate('() => document.body.innerText || document.body.textContent || ""')

        # Look for "Day X" pattern specifically
        day_match = re.search(r'\bDay\s+\d+\b', page_text, re.IGNORECASE)
        if day_match:
            day_title = day_match.group(0)
            print(f"Found day pattern: {day_title}")
            return day_title
    except Exception as e:
        print(f"Error extracting day pattern: {e}")

    # Strategy 2: Try common selectors for short titles
    selectors = [
        "h1",
        "h2",
        ".header-title",
        ".plan-title",
        ".day-title",
        "[class*='day']",
        "[class*='title']"
    ]

    for selector in selectors:
        try:
            elements = page.query_selector_all(selector)
            for el in elements:
                text = el.inner_text().strip()
                if text and len(text) < 50:  # Short titles only
                    # Clean up encoding issues
                    text = text.encode('utf-8', errors='ignore').decode('utf-8')
                    text = text.replace('‚Äô', "'").replace('üò¥', '✓').replace('√∞', '∞')

                    # Check if it looks like a day title
                    if re.search(r'\bDay\s+\d+\b', text, re.IGNORECASE):
                        return text

                    # Skip sleep mode and long descriptions
                    if ("sleep mode" not in text.lower() and
                        "plan completed" not in text.lower() and
                        "plan notes" not in text.lower() and
                        len(text.split()) <= 3):  # Max 3 words
                        return text
        except Exception:
            continue

    # Strategy 3: Look for elements that only contain "Day X" text
    try:
        all_elements = page.query_selector_all("*")
        for el in all_elements:
            try:
                text = el.inner_text().strip()
                # Look for elements with exactly "Day X" pattern
                if re.match(r'^\s*Day\s+\d+\s*$', text, re.IGNORECASE):
                    return text.strip()
            except:
                continue
    except Exception:
        pass

    # fallback
    return "Unknown Program"

def scrape_workout_history_modal(page):
    """Scrape workout history from modal - extract dates from p elements and results from span elements"""
    history_data = []
    try:
        # Wait for modal to appear and stabilize
        page.wait_for_timeout(2000)

        print("  Looking for modal content...")

        # Check if modal shows "No performance data available" and handle it
        no_data_text = page.query_selector('*:has-text("No performance data available")')
        if no_data_text:
            print("  Modal shows 'No performance data available', looking for 'Show Hidden Results' button...")

            # Look for "Show Hidden Results" button and click it
            show_results_selectors = [
                'button:has-text("Show Hidden Results")',
                '*:has-text("Show Hidden Results")',
                'a:has-text("Show Hidden Results")',
                'span:has-text("Show Hidden Results")',
                'div:has-text("Show Hidden Results")',
                # More generic selectors
                '[class*="show"]',
                '[class*="hidden"]',
                '[class*="results"]',
                # Look for clickable elements containing the text
                '*:has-text("Show Hidden Results") button',
                '*:has-text("Show Hidden Results") a',
                '*:has-text("Show Hidden Results") span'
            ]

            button_clicked = False
            for selector in show_results_selectors:
                try:
                    button = page.query_selector(selector)
                    if button:
                        print(f"    Found 'Show Hidden Results' button with selector: {selector}")
                        button.click()
                        button_clicked = True
                        break
                except Exception as e:
                    print(f"    Failed to click with selector {selector}: {e}")

            if button_clicked:
                print("  Waiting for performance data to load...")
                # Wait for data to load - check multiple conditions

                # Strategy 1: Wait for "No performance data available" to disappear
                try:
                    page.wait_for_function(
                        'document.querySelector(\'*:has-text("No performance data available")\') === null',
                        timeout=10000
                    )
                    print("    'No performance data available' text disappeared")
                except:
                    print("    Timeout waiting for 'No performance data available' to disappear")

                # Strategy 2: Wait for date elements to appear
                try:
                    page.wait_for_selector('p[class*="MuiTypography-body-sm"], *:has-text("Aug "), *:has-text("Result:")', timeout=10000)
                    print("    Performance data elements appeared")
                except:
                    print("    Timeout waiting for performance data elements")

                # Additional wait for content to stabilize
                page.wait_for_timeout(3000)
            else:
                print("  Could not find 'Show Hidden Results' button")
                # Still try to wait a bit in case data loads automatically
                print("  Waiting longer for data to load automatically...")
                page.wait_for_timeout(8000)

                # Try clicking anywhere in the modal area to trigger loading
                try:
                    modal_element = page.query_selector('[role="dialog"], .modal, [class*="modal"]')
                    if modal_element:
                        print("  Trying to click in modal area to trigger data loading...")
                        modal_element.click()
                        page.wait_for_timeout(3000)
                except Exception as e:
                    print(f"  Could not click modal: {e}")

        else:
            print("  Modal doesn't show 'No performance data available', proceeding...")
            page.wait_for_timeout(2000)

        # Debug: Show what's actually in the modal now
        try:
            modal_content_debug = page.evaluate('''() => {
                const modals = document.querySelectorAll('[role="dialog"], .modal, [class*="modal"], [class*="overlay"], [class*="popup"]');
                for (let modal of modals) {
                    if (modal.offsetHeight > 0 && modal.offsetWidth > 0) {
                        return modal.textContent || modal.innerText || '';
                    }
                }
                return document.body.textContent || document.body.innerText || '';
            }''')
            print(f"  Debug - Modal content preview: {modal_content_debug[:200]}...")

            # Check if we still have "No performance data available"
            if "no performance data available" in modal_content_debug.lower():
                print("  Warning: Modal still shows 'No performance data available'")
            else:
                print("  Modal content looks different now, proceeding with extraction")
        except Exception as e:
            print(f"  Debug error: {e}")

        # Strategy 1: Find specific date elements (p.MuiTypography-root.MuiTypography-body-sm.css-ak39qi)
        print("  Looking for date elements...")
        date_selectors = [
            'p.MuiTypography-root.MuiTypography-body-sm.css-ak39qi',
            'p[class*="MuiTypography-body-sm"]',
            'p[class*="css-ak39qi"]',
            'p[class*="MuiTypography-root"]'
        ]

        dates_found = []
        for selector in date_selectors:
            try:
                date_elements = page.query_selector_all(selector)
                for element in date_elements:
                    date_text = element.inner_text().strip()
                    # Check if it looks like a date (contains month and year)
                    if re.search(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?\s+\d{4}\b', date_text, re.IGNORECASE):
                        dates_found.append(date_text)
                        print(f"    Found date element: {date_text}")
                if dates_found:
                    break  # Found dates with this selector, stop trying others
            except Exception as e:
                print(f"    Date selector failed {selector}: {e}")

        # Strategy 2: Find result elements that come after "Result:" text
        print("  Looking for result elements...")
        results_found = []

        # Find all elements that contain "Result:" and then look for the next span
        result_elements = page.query_selector_all('*:has-text("Result:")')
        for result_element in result_elements:
            try:
                # Look for the next span element after "Result:"
                next_span = result_element.evaluate('''el => {
                    // Look for next span sibling
                    let next = el.nextElementSibling;
                    while (next) {
                        if (next.tagName.toLowerCase() === 'span') {
                            return next;
                        }
                        // Also check children
                        let span = next.querySelector('span');
                        if (span) {
                            return span;
                        }
                        next = next.nextElementSibling;
                    }

                    // Look within the same element
                    let spans = el.querySelectorAll('span');
                    for (let span of spans) {
                        if (!span.textContent.toLowerCase().includes('result:')) {
                            return span;
                        }
                    }
                    return null;
                }''')

                if next_span:
                    result_text = result_element.evaluate('''el => {
                        let next = el.nextElementSibling;
                        while (next) {
                            if (next.tagName.toLowerCase() === 'span') {
                                return next.textContent;
                            }
                            let span = next.querySelector('span');
                            if (span) {
                                return span.textContent;
                            }
                            next = next.nextElementSibling;
                        }

                        let spans = el.querySelectorAll('span');
                        for (let span of spans) {
                            if (!span.textContent.toLowerCase().includes('result:')) {
                                return span.textContent;
                            }
                        }
                        return '';
                    }''')

                    if result_text and result_text.strip():
                        cleaned_result = result_text.strip()
                        # Skip if it's just "Result:" or similar
                        if cleaned_result.lower() not in ['result:', 'result', 'last:', 'last']:
                            results_found.append(cleaned_result)
                            print(f"    Found result: {cleaned_result}")

            except Exception as e:
                print(f"    Error processing result element: {e}")

        # Strategy 3: Find all spans and check if they follow "Result:" pattern
        if not results_found:
            print("  Looking for span elements with results...")
            all_spans = page.query_selector_all('span')

            for span in all_spans:
                try:
                    span_text = span.inner_text().strip()
                    if span_text and not span_text.lower() in ['result:', 'result', 'last:', 'last']:
                        # Check if this span follows a "Result:" text
                        preceding_text = span.evaluate('''el => {
                            let text = '';
                            let node = el.previousSibling;
                            let count = 0;
                            while (node && count < 5) {
                                if (node.nodeType === 3) { // Text node
                                    text = node.textContent + ' ' + text;
                                } else if (node.textContent) {
                                    text = node.textContent + ' ' + text;
                                }
                                node = node.previousSibling;
                                count++;
                            }
                            return text.toLowerCase();
                        }''')

                        if preceding_text and 'result:' in preceding_text:
                            # Skip if it's just "Result:" or similar
                            if span_text.lower() not in ['result:', 'result', 'last:', 'last']:
                                results_found.append(span_text)
                                print(f"    Found result span: {span_text}")
                except Exception as e:
                    continue

        # Strategy 4: Pair dates with results
        print(f"  Found {len(dates_found)} dates and {len(results_found)} results")

        if dates_found or results_found:
            # Create date-result pairs, ensuring we have valid data
            max_entries = max(len(dates_found), len(results_found))

            seen_combinations = set()  # Track duplicates

            for i in range(max_entries):
                date = dates_found[i] if i < len(dates_found) else ""
                result = results_found[i] if i < len(results_found) else ""

                # Clean up the result
                if result:
                    result = result.strip()
                    # Skip invalid results
                    if result.lower() in ['result:', 'result', 'last:', 'last', '']:
                        result = ""

                # Only add if we have BOTH date AND result (no empty dates allowed)
                if date and result:
                    # Create a combination key to check for duplicates
                    combo_key = (date.strip(), result.strip())

                    if combo_key not in seen_combinations:
                        seen_combinations.add(combo_key)
                        history_data.append({
                            "date": date,
                            "result": result
                        })
                        print(f"    Paired entry {i+1}: Date='{date}', Result='{result}'")
                    else:
                        print(f"    Skipping duplicate: Date='{date}', Result='{result}'")

        # Strategy 5: If no structured data found, parse modal text for patterns
        if not history_data:
            print("  No structured data found, parsing modal text...")

            modal_text = page.evaluate('''() => {
                const modals = document.querySelectorAll('[role="dialog"], .modal, [class*="modal"], [class*="overlay"], [class*="popup"]');
                for (let modal of modals) {
                    if (modal.offsetHeight > 0 && modal.offsetWidth > 0) {
                        return modal.textContent || modal.innerText || '';
                    }
                }
                return document.body.textContent || document.body.innerText || '';
            }''')

            if modal_text:
                # Look for date patterns
                date_pattern = r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?\s+\d{4}\b'
                dates = re.findall(date_pattern, modal_text, re.IGNORECASE)

                # Look for result patterns
                result_pattern = r'Result:\s*([^\n\r]+)'
                results = re.findall(result_pattern, modal_text, re.IGNORECASE)

                max_entries = max(len(dates), len(results)) if dates or results else 0
                seen_combinations = set()

                for i in range(max_entries):
                    date = dates[i] if i < len(dates) else ""
                    result = results[i].strip() if i < len(results) else ""

                    # Clean up result
                    if result and result.lower() in ['result:', 'result', 'last:', 'last']:
                        result = ""

                    # Only add if we have BOTH date AND result
                    if date and result:
                        combo_key = (date.strip(), result.strip())
                        if combo_key not in seen_combinations:
                            seen_combinations.add(combo_key)
                            history_data.append({
                                "date": date,
                                "result": result
                            })

    except Exception as e:
        print(f"  Error scraping modal: {e}")

    print(f"  Extracted {len(history_data)} history entries")
    return history_data

def close_modal(page):
    """Close the modal popup"""
    try:
        # Try multiple common close button selectors
        close_selectors = [
            '[class*="close"]',
            '.modal-close',
            '[aria-label="Close"]',
            '[title="Close"]',
            'button:has-text("Close")',
            'button:has-text("×")',
            '.overlay',
            '[class*="backdrop"]'
        ]

        for selector in close_selectors:
            close_button = page.query_selector(selector)
            if close_button:
                close_button.click()
                page.wait_for_timeout(500)  # Wait for modal to close
                return

        # If no close button found, try pressing Escape
        page.keyboard.press('Escape')
        page.wait_for_timeout(500)

    except Exception as e:
        print(f"Error closing modal: {e}")

def scrape_workout_page(page, url, fallback_program_name=None):
    program_title = get_program_title(page)

    # Use fallback program name if extraction failed
    if not program_title or program_title == "Unknown Program":
        if fallback_program_name:
            program_title = fallback_program_name
            print(f"  Using fallback program name: {program_title}")

    workout_data = []

    # Find all workout boxes - try multiple strategies
    workout_boxes = []

    # Strategy 1: Find divs containing checkboxes
    checkbox_containers = page.query_selector_all('div:has(input[type="checkbox"])')
    workout_boxes.extend(checkbox_containers)

    # Strategy 2: Common workout/exercise container classes
    common_selectors = [
        '[class*="workout"]',
        '[class*="exercise"]',
        '.workout-box',
        '.exercise-box',
        '[class*="plan-item"]',
        '[class*="day-item"]',
        '.list-item'
    ]

    for selector in common_selectors:
        elements = page.query_selector_all(selector)
        for el in elements:
            if el.query_selector('input[type="checkbox"]'):
                workout_boxes.append(el)

    # Remove duplicates
    unique_boxes = []
    seen_elements = set()
    for box in workout_boxes:
        box_id = box.evaluate('el => el.outerHTML')
        if box_id not in seen_elements:
            seen_elements.add(box_id)
            unique_boxes.append(box)

    print(f"Found {len(unique_boxes)} potential workout boxes")

    for i, box in enumerate(unique_boxes):
        try:
            # 1. Verify this box has a checkbox
            checkbox = box.query_selector('input[type="checkbox"]')
            if not checkbox:
                continue

            print(f"Processing workout box {i+1}")

            # 2. Get workout name - try multiple approaches
            workout_name = ""

            # Approach A: Look for label associated with checkbox
            try:
                checkbox_id = checkbox.get_attribute('id')
                if checkbox_id:
                    label = box.query_selector(f'label[for="{checkbox_id}"]')
                    if label:
                        workout_name = label.inner_text().strip()
            except:
                pass

            # Approach B: Look for common workout name patterns
            if not workout_name:
                name_selectors = [
                    'label',
                    '[class*="name"]',
                    '[class*="title"]',
                    'h3',
                    'h4',
                    'h5',
                    '.workout-title',
                    '.exercise-name',
                    'span',
                    'div'
                ]

                for selector in name_selectors:
                    name_element = box.query_selector(selector)
                    if name_element:
                        text = name_element.inner_text().strip()
                        # Check if this looks like a workout name (contains expected patterns)
                        if text and any(keyword in text for keyword in ['BB', 'DB', 'Squat', 'Curl', 'Raise', 'Press', 'Row', 'Pull', 'Push']):
                            workout_name = text
                            break
                        elif text and len(text) > 3 and len(text) < 50:  # Reasonable length
                            workout_name = text

            # Approach C: Get all text in the box and try to extract workout name
            if not workout_name:
                try:
                    box_text = box.inner_text().strip()
                    lines = [line.strip() for line in box_text.split('\n') if line.strip()]
                    for line in lines:
                        if any(keyword in line for keyword in ['BB', 'DB', 'Squat', 'Curl', 'Raise', 'Press', 'Row', 'Pull', 'Push']):
                            workout_name = line
                            break
                    if not workout_name and lines:
                        workout_name = lines[0]  # First non-empty line
                except:
                    pass

            if not workout_name:
                workout_name = f"Unknown Workout {i+1}"

            # Get all text in the box early (needed for various checks)
            box_text = box.inner_text()

            # Clean up text encoding issues
            workout_name = workout_name.encode('utf-8', errors='ignore').decode('utf-8')
            # Fix common encoding issues
            workout_name = workout_name.replace('‚Äô', "'").replace('üò¥', '✓').replace('√∞', '∞')

            # Skip if this looks like a sleep mode, continuation message, program name, or group name
            skip_patterns = [
                "sleep mode",
                "click/tap to continue",
                "day 1", "day 2", "day 3", "day 4", "day 5", "day 6", "day 7",
                "plan completed",
                "plan notes",
                "superset",
                "save time",
                "group",
                "circuit"
            ]

            # Also skip if it looks like a group name (contains parentheses with descriptive text)
            group_pattern = r'\([^)]*(?:save time|group|circuit|superset)[^)]*\)'
            is_group_name = re.search(group_pattern, workout_name.lower())

            # Skip if it matches skip patterns or is a group name
            if any(pattern in workout_name.lower() for pattern in skip_patterns) or is_group_name:
                print(f"  Skipping non-workout entry/group: {workout_name}")
                continue

            # Additional check: if this box doesn't have sets/reps/rest info, it might be a group header
            has_workout_data = any(keyword in box_text.lower() for keyword in ['sets:', 'reps:', 'rest:', 'last:'])
            if not has_workout_data:
                print(f"  Skipping box without workout data: {workout_name}")
                continue

            print(f"  Found workout: {workout_name}")

            # 3. Get Reps, Sets, Rest values - try multiple approaches
            sets = ""
            reps = ""
            rest = ""

            # Strategy A: Look for labeled values (Sets: 3, Reps: 10, etc.)
            sets_match = re.search(r'Sets?:?\s*(\d+)', box_text, re.IGNORECASE)
            if sets_match:
                sets = sets_match.group(1)

            reps_match = re.search(r'Reps?:?\s*(\d+)', box_text, re.IGNORECASE)
            if reps_match:
                reps = reps_match.group(1)

            # Enhanced rest pattern matching for complete time ranges
            rest_patterns = [
                # Complete time ranges like "1:30-2:00 min"
                r'Rest:?\s*(\d+:\d+\s*[-–]\s*\d+:\d+\s*(?:min|mins?|minutes?)?)',
                r'Rest\s*[:\-]\s*(\d+:\d+\s*[-–]\s*\d+:\d+\s*(?:min|mins?|minutes?)?)',

                # Simple ranges like "1-1:30"
                r'Rest:?\s*(\d+\s*[-–]\s*\d+:\d+)',
                r'Rest\s*[:\-]\s*(\d+\s*[-–]\s*\d+:\d+)',

                # Time formats like "1:30" with units
                r'Rest:?\s*(\d+:\d+)\s*(min|mins?|minutes?)',
                r'Rest\s*[:\-]\s*(\d+:\d+)\s*(min|mins?|minutes?)',

                # Just time like "1:00"
                r'Rest:?\s*(\d+:\d+)',
                r'Rest\s*[:\-]\s*(\d+:\d+)',

                # Regular number patterns with units
                r'Rest:?\s*(\d+(?:\.\d+)?)\s*(min|sec|s|m|mins?|secs?|minutes?|seconds?)',
                r'Rest\s*[:\-]\s*(\d+(?:\.\d+)?)\s*(min|sec|s|m|mins?|secs?|minutes?|seconds?)',

                # Rest anywhere in text with time ranges
                r'(\d+:\d+\s*[-–]\s*\d+:\d+\s*(?:min|mins?|minutes?)?)',
                r'(\d+\s*[-–]\s*\d+:\d+)',

                # Just numbers after Rest:
                r'Rest:?\s*(\d+(?:\.\d+)?)',
            ]

            for pattern in rest_patterns:
                rest_match = re.search(pattern, box_text, re.IGNORECASE)
                if rest_match:
                    if len(rest_match.groups()) >= 2 and rest_match.group(2):
                        rest = f"{rest_match.group(1)} {rest_match.group(2)}"
                    else:
                        rest = rest_match.group(1)
                    break

            # Strategy B: Look for input fields and spans with these values
            for field_name, field_var in [("sets", "sets"), ("reps", "reps"), ("rest", "rest")]:
                if not locals()[field_var]:  # If not found yet
                    # Try input fields
                    input_selectors = [
                        f'input[name*="{field_name}"]',
                        f'input[placeholder*="{field_name}"]',
                        f'label:has-text("{field_name.title()}") + input',
                        f'*:has-text("{field_name.title()}:") + input'
                    ]

                    for selector in input_selectors:
                        element = box.query_selector(selector)
                        if element:
                            value = element.get_attribute('value') or element.inner_text().strip()
                            if value:
                                locals()[field_var] = value
                                break

                    # Try span/div elements near the label
                    if not locals()[field_var]:
                        text_selectors = [
                            f'*:has-text("{field_name.title()}:") + *',
                            f'[class*="{field_name}"]',
                            f'span:near(*:has-text("{field_name.title()}"))'
                        ]

                        for selector in text_selectors:
                            try:
                                element = box.query_selector(selector)
                                if element:
                                    text = element.inner_text().strip()
                                    # Extract number from text
                                    number_match = re.search(r'\d+(?:\.\d+)?', text)
                                    if number_match:
                                        locals()[field_var] = number_match.group(0)
                                        break
                            except:
                                pass

            print(f"  Sets: {sets}, Reps: {reps}, Rest: {rest}")

            # 4. Click on specific "Last:" span element to open modal
            last_link = None

            # Primary selector for the specific MUI span element
            primary_selectors = [
                'span.MuiTypography-root.MuiTypography-link.css-lw3xjb:has-text("Last:")',
                'span[class*="MuiTypography-link"]:has-text("Last:")',
                'span[class*="css-lw3xjb"]:has-text("Last:")'
            ]

            # Try the specific selectors first
            for selector in primary_selectors:
                try:
                    element = box.query_selector(selector)
                    if element:
                        print(f"    Found 'Last:' with primary selector: {selector}")
                        last_link = element
                        break
                except Exception as e:
                    print(f"    Primary selector failed {selector}: {e}")

            # Fallback selectors if primary ones don't work
            if not last_link:
                fallback_selectors = [
                    'span:has-text("Last:")',
                    '*:has-text("Last:") span',
                    'a:has-text("Last:")',
                    'button:has-text("Last:")',
                    '*:has-text("Last:")',
                    '[class*="last"]'
                ]

                for selector in fallback_selectors:
                    try:
                        element = box.query_selector(selector)
                        if element:
                            print(f"    Found 'Last:' with fallback selector: {selector}")
                            # Check if it's clickable
                            tag_name = element.evaluate('el => el.tagName.toLowerCase()')
                            has_click = element.evaluate('el => el.onclick !== null || el.addEventListener !== undefined')

                            if tag_name in ['a', 'button', 'span'] or has_click:
                                last_link = element
                                break
                    except Exception as e:
                        print(f"    Fallback selector failed {selector}: {e}")

            workout_history = []
            if last_link:
                try:
                    print(f"Clicking 'Last:' link for workout: {workout_name}")
                    last_link.click()
                    page.wait_for_timeout(1000)  # Wait for modal to open

                    # 4. Scrape history from modal
                    workout_history = scrape_workout_history_modal(page)

                    # Close modal
                    close_modal(page)
                    page.wait_for_timeout(500)  # Wait for modal to close

                except Exception as e:
                    print(f"Error processing 'Last:' link for {workout_name}: {e}")

            # Create base workout data
            base_data = {
                "Program": program_title,
                "Workout": workout_name,
                "Sets": sets,
                "Reps": reps,
                "Rest": rest,
                "URL": url
            }

            # If we have history, create one row per history entry
            if workout_history:
                for history in workout_history:
                    # Final validation - only add if we have valid date and result
                    if (history["date"] and history["result"] and
                        history["result"].lower() not in ['result:', 'result', 'last:', 'last']):
                        workout_data.append({
                            **base_data,
                            "History_Date": history["date"],
                            "History_Result": history["result"]
                        })
            # Note: No else clause - we don't want rows without history data

        except Exception as e:
            print(f"Error processing workout box: {e}")
            continue

    # Final cleanup: remove any duplicates based on all relevant fields
    if workout_data:
        print(f"  Raw workout data: {len(workout_data)} entries")

        # Remove duplicates based on combination of key fields
        seen_entries = set()
        cleaned_data = []

        for entry in workout_data:
            # Create a key from the important fields
            key = (
                entry.get("Program", ""),
                entry.get("Workout", ""),
                entry.get("History_Date", ""),
                entry.get("History_Result", "")
            )

            if key not in seen_entries:
                seen_entries.add(key)
                cleaned_data.append(entry)
            else:
                print(f"    Removing duplicate entry: {entry.get('Workout', 'Unknown')} - {entry.get('History_Date', '')} - {entry.get('History_Result', '')}")

        print(f"  Final cleaned data: {len(cleaned_data)} entries")
        return cleaned_data

    return workout_data

def scrape_checkin_page(page, url, fallback_program_name=None):
    checkin_data = []
    program_title = get_program_title(page)

    # Use fallback program name if extraction failed
    if not program_title or program_title == "Unknown Program":
        if fallback_program_name:
            program_title = fallback_program_name
            print(f"  Using fallback program name: {program_title}")

    # Enhanced field mapping for comprehensive body measurements
    field_mapping = {
        # Weight
        "Bodyweight": ["Bodyweight", "Weight", "Body Weight", "weight"],

        # Chest measurements
        "Chest_inches": ["Chest", "Chest (inches)", "chest"],

        # Waist measurements (Upper and Lower)
        "Waist_Upper_inches": ["Waist (Upper)", "Waist Upper", "Upper Waist", "waist upper"],
        "Waist_Lower_inches": ["Waist (Lower)", "Waist Lower", "Lower Waist", "waist lower", "Waist", "waist"],

        # Hip measurements
        "Hip_inches": ["Hip", "Hip (Inches)", "Hips", "hip"],

        # Arm measurements (Upper and Forearm)
        "Arms_Upper_inches": ["Arms (Upper)", "Upper Arms", "Arms Upper", "Biceps", "arms upper"],
        "Arms_Forearm_inches": ["Arms (Forearm)", "Forearm", "Arms Forearm", "forearm"],

        # Leg measurements (Thighs and Calves)
        "Legs_Thighs_inches": ["Legs (Thighs)", "Thighs", "Legs Thighs", "Thigh", "thighs"],
        "Legs_Calves_inches": ["Legs (Calves)", "Calves", "Legs Calves", "Calf", "calves"]
    }

    stats_map = {}

    print(f"  Scanning check-in page for body measurements...")

    # Strategy 1: Look for input fields with labels
    for field_name, label_variations in field_mapping.items():
        found_value = None

        for label in label_variations:
            try:
                # Try different input field selectors
                selectors = [
                    f'label:has-text("{label}") + input',
                    f'*:has-text("{label}") + input',
                    f'input[placeholder*="{label}"]',
                    f'input[name*="{label.lower()}"]',
                    f'input[id*="{label.lower()}"]'
                ]

                for selector in selectors:
                    inp = page.query_selector(selector)
                    if inp:
                        value = inp.get_attribute("value")
                        if value and value.strip():
                            found_value = value.strip()
                            print(f"    Found {field_name}: {found_value} (using {label})")
                            break

                if found_value:
                    break

            except Exception as e:
                continue

        # Strategy 2: Look for the field by scanning all text and nearby inputs
        if not found_value:
            try:
                # Find elements containing the label text
                for label in label_variations:
                    label_elements = page.query_selector_all(f'*:has-text("{label}")')
                    for label_element in label_elements:
                        try:
                            # Look for input fields near this label
                            parent = label_element.evaluate('el => el.parentElement')
                            if parent:
                                nearby_inputs = label_element.evaluate('''el => {
                                    const inputs = el.parentElement.querySelectorAll('input');
                                    for (let input of inputs) {
                                        if (input.value && input.value.trim()) {
                                            return input.value;
                                        }
                                    }
                                    return null;
                                }''')

                                if nearby_inputs:
                                    found_value = nearby_inputs.strip()
                                    print(f"    Found {field_name}: {found_value} (nearby input)")
                                    break

                        except:
                            continue

                    if found_value:
                        break

            except Exception as e:
                continue

        # Store the value if found
        if found_value:
            stats_map[field_name] = found_value
        else:
            stats_map[field_name] = ""  # Empty if not found

    # Strategy 3: Look for any other measurement fields we might have missed
    try:
        all_inputs = page.query_selector_all('input[type="text"], input[type="number"], input:not([type])')
        for inp in all_inputs:
            try:
                placeholder = inp.get_attribute("placeholder")
                name = inp.get_attribute("name")
                value = inp.get_attribute("value")

                if value and value.strip():
                    # Check if this looks like a measurement we haven't captured
                    context = ""
                    if placeholder:
                        context += placeholder + " "
                    if name:
                        context += name + " "

                    # Look for measurement-related keywords
                    measurement_keywords = ["inch", "inches", "lbs", "kg", "weight", "circumference"]
                    if any(keyword in context.lower() for keyword in measurement_keywords):
                        # Add to other measurements if not already captured
                        field_key = f"Other_{name or placeholder or 'measurement'}"
                        if field_key not in stats_map:
                            stats_map[field_key] = value.strip()
                            print(f"    Found additional measurement {field_key}: {value.strip()}")

            except:
                continue

    except Exception as e:
        print(f"  Error scanning additional inputs: {e}")

    # Note: The following qualitative questions may show "Last: Untracked" and should be ignored:
    # - How was your adherence to the diet this week?
    # - Did you miss any workouts?
    # - How was your sleep quality within this week?
    # - How were your motivation levels with your workout this week?
    # - Any stressors with regards to family, work, or exercise?
    # - Any feedback on how your coaching experience can be improved or something you need?
    #
    # Body measurements (Bodyweight, Chest, Waist, Hip, Arms, Legs) should never be untracked

    checkin_data.append({
        "Program": program_title,
        **stats_map,
        "URL": url,
        "Scrape_Date": timestamp()
    })

    return checkin_data

def scrape_urls(urls):
    """Original function for backward compatibility"""
    url_data = [(url, None) for url in urls]  # Convert to (url, program_name) tuples
    return scrape_urls_with_programs(url_data)

def scrape_urls_with_programs(url_program_pairs):
    """Enhanced function that accepts (url, program_name) pairs"""
    ensure_output_folder()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        print(f"Starting to scrape {len(url_program_pairs)} URLs...")

        for i, (url, program_name) in enumerate(url_program_pairs, 1):
            print(f"\n{'='*60}")
            print(f"Processing URL {i}/{len(url_program_pairs)}: {url}")
            if program_name:
                print(f"Expected program name: {program_name}")
            print(f"{'='*60}")

            try:
                # Navigate to the URL
                print("Navigating to URL...")
                page.goto(url)

                # Wait for page to load properly - multiple strategies
                print("Waiting for page to load...")

                # Wait for network to be idle
                page.wait_for_load_state("networkidle", timeout=10000)

                # Additional wait for dynamic content
                page.wait_for_timeout(3000)

                # Determine if this is a check-in page or workout page
                is_checkin_page = False
                checkin_indicators = [
                    'input[placeholder*="weight"]',
                    'input[placeholder*="inches"]',
                    'input[placeholder*="circumference"]',
                    '*:has-text("Bodyweight")',
                    '*:has-text("Chest")',
                    '*:has-text("Waist")',
                    '*:has-text("Hip")',
                    '*:has-text("Arms")',
                    '*:has-text("Legs")',
                    '*:has-text("measurements")',
                    '*:has-text("body composition")'
                ]

                for indicator in checkin_indicators:
                    if page.query_selector(indicator):
                        is_checkin_page = True
                        print("Detected check-in page")
                        break

                # Wait for common elements that indicate page is ready
                ready_selectors = [
                    'input[type="checkbox"]',
                    '[class*="workout"]',
                    '[class*="exercise"]',
                    'h1',
                    'body'
                ]

                for selector in ready_selectors:
                    try:
                        page.wait_for_selector(selector, timeout=5000)
                        print(f"Page ready - found: {selector}")
                        break
                    except:
                        continue

                # Additional wait to ensure everything is loaded
                page.wait_for_timeout(2000)

                # Determine page type and scrape based on URL keywords or page content
                if ("checkin" in url.lower() or "check-in" in url.lower() or "vital" in url.lower() or
                    "measurement" in url.lower() or "stats" in url.lower() or is_checkin_page):
                    print("Detected check-in page")
                    checkin_data = scrape_checkin_page(page, url, program_name)

                    if checkin_data:
                        # Use program name from CSV for filename
                        final_program_name = program_name if program_name else 'Unknown'
                        safe_program_name = safe_filename(final_program_name, 30)
                        from datetime import datetime
                        short_timestamp = datetime.now().strftime("%m%d_%H%M")
                        filename_base = safe_filename(f"checkin_{safe_program_name}_{short_timestamp}", 60)

                        write_to_csv(checkin_data, f"{filename_base}.csv")
                        write_to_xlsx(checkin_data, f"{filename_base}.xlsx")
                        print(f"Saved {len(checkin_data)} check-in records to {filename_base}.csv/.xlsx")
                    else:
                        print("No check-in data found")

                else:
                    print("Detected workout page")
                    workout_data = scrape_workout_page(page, url, program_name)

                    if workout_data:
                        # Use program name from CSV or extracted name for filename
                        final_program_name = program_name if program_name else workout_data[0].get('Program', 'Unknown')
                        safe_program_name = safe_filename(final_program_name, 30)

                        # Create shorter timestamp (just date and hour-minute)
                        from datetime import datetime
                        short_timestamp = datetime.now().strftime("%m%d_%H%M")

                        filename_base = safe_filename(f"workout_{safe_program_name}_{short_timestamp}", 60)

                        write_to_csv(workout_data, f"{filename_base}.csv")
                        write_to_xlsx(workout_data, f"{filename_base}.xlsx")
                        print(f"Saved {len(workout_data)} workout records to {filename_base}.csv/.xlsx")
                    else:
                        print("No workout data found")

                print(f"Completed processing URL {i}/{len(url_program_pairs)}")

                # Small delay between URLs to be polite
                if i < len(url_program_pairs):
                    print("Waiting before next URL...")
                    page.wait_for_timeout(1000)

            except Exception as e:
                print(f"Error processing URL {url}: {e}")
                continue

        print(f"\n{'='*60}")
        print("All URLs processed! Check the output/ folder for individual CSV/XLSX files.")
        print("You can now run the merge script to combine all files if needed.")
        browser.close()

def read_csv_file(csv_file_path):
    """Read CSV file and return list of (program_name, url) tuples"""
    url_program_pairs = []
    try:
        with open(csv_file_path, 'r', encoding='utf-8') as file:
            csv_reader = csv.reader(file)
            next(csv_reader)  # Skip header row

            for row in csv_reader:
                if len(row) >= 2:
                    program_name = row[0].strip()
                    url = row[1].strip()
                    if program_name and url:
                        url_program_pairs.append((url, program_name))

        print(f"Read {len(url_program_pairs)} program URLs from CSV file")
        return url_program_pairs

    except Exception as e:
        print(f"Error reading CSV file: {e}")
        return []

def scrape_from_csv(csv_file_path):
    """Main function to scrape from a CSV file"""
    print(f"Reading URLs from CSV file: {csv_file_path}")

    url_program_pairs = read_csv_file(csv_file_path)

    if not url_program_pairs:
        print("No valid URLs found in CSV file!")
        return

    print(f"Found {len(url_program_pairs)} programs to scrape:")
    for url, program_name in url_program_pairs:
        print(f"  - {program_name}: {url}")

    print("\nStarting scraping process...")
    scrape_urls_with_programs(url_program_pairs)
