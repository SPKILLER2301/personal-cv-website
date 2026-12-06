const CV_HEADERS = [
  'Section', 'Title', 'Subtitle', 'Period', 'Role_Or_Level',
  'Metric_Or_URL', 'Link_Label', 'Description',
];

const CV_PROFILE_FIELDS = new Set([
  'name', 'headline', 'location', 'phone', 'email', 'summary', 'interests', 'avatarUrl',
]);

// Columns that the public CV actually uses in each section.
const CV_SECTION_COLUMNS = {
  PersonalInfo: [2, 5],
  Language: [2, 4],
  Achievement: [2],
  Experience: [2, 3, 4, 5, 6, 7],
  Project: [2, 3, 4, 5, 6, 7],
  Education: [2, 3, 4, 5, 7],
  Skill: [4],
};

function doGet() {
  try {
    const sheetId = PropertiesService.getScriptProperties().getProperty('CV_SHEET_ID');
    if (!sheetId || !/^[A-Za-z0-9_-]+$/.test(sheetId)) {
      throw new Error('Missing spreadsheet configuration.');
    }

    const response = Sheets.Spreadsheets.Values.get(sheetId, "'CV_Data'!A:H", {
      valueRenderOption: 'FORMATTED_VALUE',
    });
    return cvJson_(readCvRows_(response.values || []));
  } catch (error) {
    // Do not return spreadsheet IDs, service errors, or source cells.
    return cvJson_({ error: 'CV data is unavailable.' });
  }
}

function cvJson_(payload) {
  return ContentService.createTextOutput(JSON.stringify(payload))
    .setMimeType(ContentService.MimeType.JSON);
}

function readCvRows_(rows) {
  const [header, ...dataRows] = rows;
  if (!header || CV_HEADERS.some((expected, index) => header[index] !== expected)) {
    throw new Error('Unexpected CV_Data headers.');
  }

  const profile = {};
  const sections = {};
  for (const section of Object.keys(CV_SECTION_COLUMNS)) {
    sections[section] = [];
  }

  for (const row of dataRows) {
    const section = cvCell_(row, 0);
    const title = cvCell_(row, 1);
    if (!title) continue;

    if (section === 'Profile' && CV_PROFILE_FIELDS.has(title)) {
      profile[title] = cvCell_(row, 2);
    } else if (Object.prototype.hasOwnProperty.call(CV_SECTION_COLUMNS, section)) {
      const publicRow = [title, '', '', '', '', '', ''];
      for (const index of CV_SECTION_COLUMNS[section]) {
        publicRow[index - 1] = cvCell_(row, index);
      }
      sections[section].push(publicRow);
    }
  }

  if (!Object.keys(profile).length && Object.values(sections).every(section => !section.length)) {
    throw new Error('Missing CV content.');
  }
  return { profile, sections };
}

function cvCell_(row, index) {
  return String(row[index] ?? '').trim();
}
