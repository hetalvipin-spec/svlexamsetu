-- CBSE Class 10 Information Technology (402) - Previous Year Questions (PYQ)
-- MySQL 8.0+ compatible

CREATE TABLE IF NOT EXISTS cbse_it_class10_20yr_pyq (
    question_no INT PRIMARY KEY AUTO_INCREMENT,
    subject VARCHAR(60) DEFAULT 'Information Technology (402)',
    class_level VARCHAR(15) DEFAULT 'Class 10',
    chapter_name VARCHAR(120) NOT NULL,
    question_with_year TEXT NOT NULL,
    option_a VARCHAR(255) NOT NULL,
    option_b VARCHAR(255) NOT NULL,
    option_c VARCHAR(255) NOT NULL,
    option_d VARCHAR(255) NOT NULL,
    correct_answer CHAR(1) NOT NULL,
    explanation TEXT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO cbse_it_class10_20yr_pyq (
    chapter_name,
    question_with_year,
    option_a,
    option_b,
    option_c,
    option_d,
    correct_answer,
    explanation
) VALUES
-- UNIT 1: COMMUNICATION SKILLS-II
(
    'Communication Skills-II',
    'Which of the following is NOT an element of the communication cycle? (CBSE 2023)',
    'Sender',
    'Channel',
    'Receiver',
    'Time',
    'D',
    'The communication cycle comprises Sender, Message, Encoding, Channel, Receiver, Decoding, and Feedback. Time is an environmental factor, not a core element.'
),
(
    'Communication Skills-II',
    '________ feedback is specific information, in the form of written comments or verbal conversations, that help the learner understand what she or he needs to do in order to improve. (CBSE 2024)',
    'Descriptive',
    'Specific',
    'General',
    'Sign',
    'A',
    'Descriptive feedback gives detailed, constructive instructions on how a learner can improve rather than offering a simple grade or vague comment.'
),
(
    'Communication Skills-II',
    'Which of the following is an example of a barrier to effective communication caused by language differences or unfamiliar jargon? (CBSE 2021)',
    'Physical Barrier',
    'Linguistic Barrier',
    'Interpersonal Barrier',
    'Organizational Barrier',
    'B',
    'Linguistic barriers occur when the sender and receiver do not share a common language or use technical jargon unfamiliar to the listener.'
),
(
    'Communication Skills-II',
    'In the 7 Cs of effective communication, which "C" ensures that the message contains all necessary facts the receiver needs to take action? (CBSE 2025)',
    'Concise',
    'Complete',
    'Courteous',
    'Coherent',
    'B',
    'Completeness means the message includes all relevant details, dates, and instructions required for the audience to respond accurately.'
),
(
    'Communication Skills-II',
    'Maintaining straight posture and making appropriate eye contact during an interview falls under which type of communication? (CBSE 2020)',
    'Verbal Communication',
    'Written Communication',
    'Non-Verbal Communication',
    'Visual Communication',
    'C',
    'Body language, facial expressions, posture, and eye contact are forms of non-verbal communication.'
),

-- UNIT 2: SELF-MANAGEMENT SKILLS-II
(
    'Self-Management Skills-II',
    'High expectations from self can leave one with chronic anxiety and stress, thus leading to ________ stress. (CBSE 2022)',
    'Physical',
    'Emotional',
    'Mental',
    'Financial',
    'C',
    'Unrealistic self-expectations overload mental capacity and trigger chronic anxiety and mental stress.'
),
(
    'Self-Management Skills-II',
    'Ravi works hard to get the best student award at the end of the year. What type of motivation is this? (CBSE 2023)',
    'Internal',
    'External',
    'Both internal and external',
    'Not any specific type of motivation',
    'B',
    'External (extrinsic) motivation is driven by external rewards such as prizes, awards, grades, or public praise.'
),
(
    'Self-Management Skills-II',
    'Which stress management technique involves focusing awareness on the present moment and breathing calmly to reduce cortisol levels? (CBSE 2024)',
    'Procrastination',
    'Mindfulness and Meditation',
    'Multitasking',
    'Overworking',
    'B',
    'Mindfulness meditation calms the nervous system, lowers stress hormones, and restores mental focus.'
),
(
    'Self-Management Skills-II',
    'The ability to work independently without constant supervision requires strong ________. (CBSE 2021)',
    'Self-awareness and self-regulation',
    'Dependency on peers',
    'External rewards',
    'Physical strength',
    'A',
    'Independent workers rely on self-awareness to recognize their strengths/weaknesses and self-regulation to stay disciplined.'
),

-- UNIT 3: ICT SKILLS-II
(
    'ICT Skills-II',
    'Which of the following is a valid file extension for a Notepad file? (CBSE 2020)',
    '.jpg',
    '.doc',
    '.text (or .txt)',
    '.png',
    'C',
    'Windows Notepad creates plain-text files saved by default with the .txt file extension.'
),
(
    'ICT Skills-II',
    'Which key combination is used to permanently delete a file without sending it to the Recycle Bin in Windows? (CBSE 2021)',
    'Ctrl + Delete',
    'Shift + Delete',
    'Alt + Delete',
    'Tab + Delete',
    'B',
    'Shift + Delete bypasses the Recycle Bin and deletes the selected item immediately.'
),
(
    'ICT Skills-II',
    'Software that secretly monitors user keystrokes and transmits sensitive data such as passwords to an attacker is called ________. (CBSE 2018)',
    'Firewall',
    'Spyware / Keylogger',
    'Antivirus',
    'Disk Defragmenter',
    'B',
    'Spyware and keyloggers covertly record user activity and send credentials to unauthorized third parties.'
),
(
    'ICT Skills-II',
    'Which utility program rearranges fragmented data on a hard disk drive so files are stored in contiguous sectors for faster access? (CBSE 2014)',
    'Disk Cleanup',
    'Disk Defragmenter',
    'Backup Utility',
    'System Restore',
    'B',
    'Disk Defragmenter consolidates scattered file fragments on mechanical drives to reduce read/write head movement.'
),
(
    'ICT Skills-II',
    'Which of the following is an open-source operating system? (CBSE 2016)',
    'Windows 11',
    'macOS',
    'Ubuntu Linux',
    'iOS',
    'C',
    'Ubuntu is a Linux distribution released under open-source licenses allowing free use, modification, and distribution.'
),

-- UNIT 4: ENTREPRENEURIAL SKILLS-II
(
    'Entrepreneurial Skills-II',
    'Which of the following is a myth about entrepreneurship? (CBSE 2023)',
    'Entrepreneurs take calculated risks',
    'Every business idea needs to be unique or special',
    'Entrepreneurs are persistent',
    'Entrepreneurs manage finances carefully',
    'B',
    'Many successful ventures succeed by executing an existing business model better rather than inventing an entirely new product.'
),
(
    'Entrepreneurial Skills-II',
    'When an entrepreneur identifies a market gap and introduces a new product or method of production, which function is being performed? (CBSE 2024)',
    'Innovation',
    'Liquidation',
    'Delegation',
    'Audit',
    'A',
    'Innovation involves creating novel solutions, products, or processes to meet customer demand.'
),
(
    'Entrepreneurial Skills-II',
    'Which quality enables an entrepreneur to bounce back after a business failure and continue working toward goals? (CBSE 2022)',
    'Perseverance / Resilience',
    'Impulsiveness',
    'Complacency',
    'Indecisiveness',
    'A',
    'Perseverance is the determination to persist despite obstacles and setbacks.'
),

-- UNIT 5: GREEN SKILLS-II
(
    'Green Skills-II',
    'How many Sustainable Development Goals (SDGs) were adopted by the United Nations in 2015? (CBSE 2022)',
    '15',
    '17',
    '19',
    '20',
    'B',
    'The UN 2030 Agenda established 17 interconnected Sustainable Development Goals.'
),
(
    'Green Skills-II',
    'Which SDG specifically focuses on ensuring access to affordable, reliable, sustainable, and modern energy for all? (CBSE 2025)',
    'SDG 4',
    'SDG 7',
    'SDG 11',
    'SDG 13',
    'B',
    'SDG 7 is "Affordable and Clean Energy", promoting renewable energy and energy efficiency.'
),
(
    'Green Skills-II',
    'Using organic farming methods and avoiding chemical fertilizers helps prevent which environmental problem? (CBSE 2023)',
    'Soil degradation and groundwater contamination',
    'Ozone layer thickening',
    'Solar flares',
    'Tectonic shifts',
    'A',
    'Synthetic fertilizers and pesticides degrade soil fertility and leach into water tables.'
),

-- SUBJECT SPECIFIC UNIT 1: DIGITAL DOCUMENTATION (ADVANCED)
(
    'Digital Documentation (Advanced)',
    'Which feature in LibreOffice Writer allows you to apply a set of formatting attributes consistently across a document? (CBSE 2024)',
    'Templates',
    'Styles',
    'Macros',
    'Mail Merge',
    'B',
    'Styles bundle font, size, color, spacing, and alignment settings for uniform one-click formatting.'
),
(
    'Digital Documentation (Advanced)',
    'In LibreOffice Writer, which of the following is NOT a type of style? (CBSE 2023)',
    'Page Style',
    'Paragraph Style',
    'List Style',
    'Sheet Style',
    'D',
    'Writer includes Paragraph, Character, Frame, Page, List, and Table styles; Sheet styles exist in Calc.'
),
(
    'Digital Documentation (Advanced)',
    'What is the shortcut key to open the Styles and Formatting window in LibreOffice Writer? (CBSE 2021)',
    'F5',
    'F7',
    'F11',
    'F12',
    'C',
    'Pressing F11 opens or closes the Styles deck in the LibreOffice sidebar.'
),
(
    'Digital Documentation (Advanced)',
    'Which option in LibreOffice Writer allows you to apply a selected style to multiple non-contiguous areas quickly like a paintbrush? (CBSE 2024)',
    'Fill Format Mode',
    'Track Changes',
    'Mail Merge',
    'AutoText',
    'A',
    'Fill Format Mode lets you click on various paragraphs, words, or frames to apply the active style rapidly.'
),
(
    'Digital Documentation (Advanced)',
    'In LibreOffice Writer, which feature automatically builds a navigable outline based on Heading 1, Heading 2, and Heading 3 styles? (CBSE 2022)',
    'Index / Table of Contents',
    'Footer',
    'Watermark',
    'Macro Recorder',
    'A',
    'The Table of Contents generator scans paragraph heading levels to build a structured directory with page numbers.'
),
(
    'Digital Documentation (Advanced)',
    'Which image cropping option in LibreOffice Writer changes the dimensions of the picture without altering the scale of the visible portion? (CBSE 2023)',
    'Keep Scale',
    'Keep Image Size',
    'Invert',
    'Solarize',
    'A',
    'Keep Scale maintains the original proportions of the image while trimming off the outer edges.'
),
(
    'Digital Documentation (Advanced)',
    'Which feature is used to combine a standard invitation letter with a database of 200 recipient addresses? (CBSE 2015)',
    'Mail Merge',
    'Goal Seek',
    'Consolidate',
    'Subtotals',
    'A',
    'Mail Merge merges a main document template with a data source to produce personalized copies.'
),
(
    'Digital Documentation (Advanced)',
    'In Writer, what is a pre-designed document model containing predefined styles, layout, and boilerplate text called? (CBSE 2019)',
    'Template',
    'Macro',
    'Clipboard',
    'Hyperlink',
    'A',
    'A Template serves as a reusable blueprint for creating new documents with consistent structure.'
),

-- SUBJECT SPECIFIC UNIT 2: ELECTRONIC SPREADSHEET (ADVANCED)
(
    'Electronic Spreadsheet (Advanced)',
    'Which tool in Calc is used to combine data from multiple ranges or sheets into a single summary table? (CBSE 2024)',
    'Goal Seek',
    'Consolidate',
    'Scenario',
    'Solver',
    'B',
    'Data Consolidate aggregates values from multiple ranges or worksheets using functions such as Sum, Average, Min, or Max.'
),
(
    'Electronic Spreadsheet (Advanced)',
    '________ is specifically designed to minimize or maximize the result according to a set of rules that you define in a spreadsheet. (CBSE 2023)',
    'Goal Seek',
    'Scenario',
    'Solver',
    'Subtotal',
    'C',
    'Solver optimizes a target cell by adjusting multiple variable cells subject to user-defined constraints.'
),
(
    'Electronic Spreadsheet (Advanced)',
    'By default, a hyperlink in Calc is stored as a ________ hyperlink. (CBSE 2022)',
    'Relative',
    'Absolute',
    'Mixed',
    'Static',
    'B',
    'Calc stores complete directory paths (absolute links) unless relative saving is enabled in Load/Save settings.'
),
(
    'Electronic Spreadsheet (Advanced)',
    'Which "What-If" analysis tool works backward from a desired output value to find the required input value in a single formula cell? (CBSE 2021)',
    'Goal Seek',
    'Subtotal',
    'Data Validation',
    'Pivot Table',
    'A',
    'Goal Seek calculates the single input needed to achieve a specified target result in a dependent formula.'
),
(
    'Electronic Spreadsheet (Advanced)',
    'In Calc, a saved set of cell values that you can substitute automatically on your worksheet to compare different business outcomes is called a ________. (CBSE 2024)',
    'Scenario',
    'Filter',
    'Macro',
    'Comment',
    'A',
    'Scenarios store multiple sets of input values for the same cells so you can switch between "Best Case" and "Worst Case" models.'
),
(
    'Electronic Spreadsheet (Advanced)',
    'What is a recorded sequence of commands and keystrokes in Calc that automates repetitive tasks called? (CBSE 2023)',
    'Macro',
    'Scenario',
    'Consolidation',
    'Reference',
    'A',
    'Macros record user actions (stored in LibreOffice Basic) so repetitive workflows can be replayed with one click.'
),
(
    'Electronic Spreadsheet (Advanced)',
    'Which cell reference syntax correctly refers to cell B5 on a sheet named "Sales" in LibreOffice Calc? (CBSE 2020)',
    '$Sales.B5',
    'Sales!B5',
    '@Sales:B5',
    '#Sales.B5',
    'A',
    'LibreOffice Calc uses a dollar sign before the sheet name followed by a dot ($SheetName.Cell), whereas Excel uses an exclamation mark.'
),
(
    'Electronic Spreadsheet (Advanced)',
    'In a spreadsheet, which symbol makes both the column and row fixed in an absolute cell reference? (CBSE 2012)',
    '#',
    '$',
    '&',
    '%',
    'B',
    'Prefixing both column letter and row number with $ (e.g., $A$1) locks the reference during formula copying.'
),

-- SUBJECT SPECIFIC UNIT 3: DATABASE MANAGEMENT SYSTEM
(
    'Database Management System',
    'A ________ is a unique value that identifies a row in a relational database table. (CBSE 2024)',
    'Foreign Key',
    'Primary Key',
    'Candidate Key',
    'Alternate Key',
    'B',
    'A Primary Key enforces entity integrity by uniquely identifying every tuple and disallowing NULL or duplicate entries.'
),
(
    'Database Management System',
    'Which SQL command is used to modify existing records in a database table? (CBSE 2020)',
    'ALTER',
    'UPDATE',
    'MODIFY',
    'CHANGE',
    'B',
    'UPDATE modifies data values in existing rows (DML), whereas ALTER modifies table schema (DDL).'
),
(
    'Database Management System',
    'Which data type in LibreOffice Base is best suited for storing large blocks of text exceeding 255 characters? (CBSE 2023)',
    'VARCHAR',
    'CHAR',
    'LONGVARCHAR (Memo)',
    'BOOLEAN',
    'C',
    'LONGVARCHAR (Memo) stores lengthy free-form text blocks beyond standard VARCHAR limits.'
),
(
    'Database Management System',
    'In a relational database, what is a single row of data representing a complete record called? (CBSE 2019)',
    'Attribute',
    'Tuple',
    'Domain',
    'Degree',
    'B',
    'In RDBMS terminology, a row is a Tuple, a column is an Attribute, the number of columns is Degree, and the number of rows is Cardinality.'
),
(
    'Database Management System',
    'Which SQL clause is used to filter rows returned by a SELECT statement based on a specified condition? (CBSE 2022)',
    'ORDER BY',
    'GROUP BY',
    'WHERE',
    'SORT BY',
    'C',
    'The WHERE clause filters individual rows before grouping or sorting occurs.'
),
(
    'Database Management System',
    'A field in one table that refers to the Primary Key of another table to establish a link between them is called a ________. (CBSE 2021)',
    'Foreign Key',
    'Super Key',
    'Composite Key',
    'Unique Key',
    'A',
    'A Foreign Key enforces referential integrity between parent and child tables.'
),
(
    'Database Management System',
    'Which database object provides a user-friendly graphical interface for entering, viewing, and modifying data in a table one record at a time? (CBSE 2024)',
    'Query',
    'Form',
    'Report',
    'Index',
    'B',
    'Forms offer structured screen layouts for interactive data entry and editing.'
),
(
    'Database Management System',
    'Which SQL command removes all rows from a table along with its structure permanently from the database? (CBSE 2017)',
    'DELETE TABLE',
    'DROP TABLE',
    'REMOVE TABLE',
    'CLEAR TABLE',
    'B',
    'DROP TABLE is a DDL command that deletes both the table data and its schema definition.'
),
(
    'Database Management System',
    'What is the total number of attributes (columns) in a relational table called? (CBSE 2016)',
    'Cardinality',
    'Degree',
    'Tuple',
    'Domain',
    'B',
    'Degree equals the column count; Cardinality equals the row count.'
),

-- SUBJECT SPECIFIC UNIT 4: MAINTAIN HEALTH, SAFETY AND SECURE WORKING ENVIRONMENT
(
    'Maintain Health, Safety and Secure Working Environment',
    'Which of the following is an example of an ergonomic hazard in an IT workplace? (CBSE 2024)',
    'Exposed electrical wires',
    'Poorly adjusted chair height causing back strain',
    'Slippery wet floor',
    'Unsecured network router',
    'B',
    'Ergonomic hazards result from poor workstation posture, monitor height, or repetitive strain.'
),
(
    'Maintain Health, Safety and Secure Working Environment',
    'What type of fire extinguisher is suitable for electrical fires in a computer laboratory? (CBSE 2022)',
    'Water-based extinguisher',
    'Foam extinguisher',
    'Carbon Dioxide (CO2) extinguisher',
    'Wet chemical extinguisher',
    'C',
    'CO2 extinguishers smother electrical fires without conducting electricity or damaging sensitive hardware.'
),
(
    'Maintain Health, Safety and Secure Working Environment',
    'Which eye-care rule recommends looking at an object 20 feet away for 20 seconds every 20 minutes while working on a computer? (CBSE 2025)',
    '10-10-10 Rule',
    '20-20-20 Rule',
    '30-30-30 Rule',
    '50-50-50 Rule',
    'B',
    'The 20-20-20 rule relaxes ciliary eye muscles and reduces Computer Vision Syndrome (digital eye strain).'
),
(
    'Maintain Health, Safety and Secure Working Environment',
    'What does the acronym "PASS" stand for when operating a portable fire extinguisher? (CBSE 2023)',
    'Pull, Aim, Squeeze, Sweep',
    'Push, Alert, Spray, Stop',
    'Point, Activate, Shake, Spray',
    'Pull, Alert, Squeeze, Stand',
    'A',
    'PASS stands for: Pull the pin, Aim at the base of the fire, Squeeze the lever, and Sweep side to side.'
),
(
    'Maintain Health, Safety and Secure Working Environment',
    'Which condition causes pain, numbness, and tingling in the hand and wrist due to compression of the median nerve from prolonged typing? (CBSE 2024)',
    'Carpal Tunnel Syndrome',
    'Myopia',
    'Astigmatism',
    'Vertigo',
    'A',
    'Carpal Tunnel Syndrome is a common repetitive strain injury (RSI) associated with improper wrist posture during typing.'
);
