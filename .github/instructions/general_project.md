---
applyTo: '**'
---
This is a library to fetch bonds information from the US market.
This project is focused on data quality and completeness. Fetch different APIs and complement each other to achieve the most complete, precise and real data, without creating artificial data to pass tests. All data must be from real world. If something is missing, inform gracefully instead, so the calling logic handles missing data by itself.
This library should handle future changes on market, like new bonds being added and old ones removed.
Create test suit with test cases with good coverage. Fetch real data for performing the tests. Speed of tests are not as important. 
For every change, also update the test cases. If a new change happens on the implementation, change the test to adapt to the new code, as long as the code works as expected.
At the end, generate a readme file that is AI friendly so AI can create code that uses this library correctly.
Update the readme if the code changes.
Don't botter about backwards compatibility. Lets keep the code clean and optimized. 
This VSCode uses powershell on windows 10.
This library will be private, at github repo, only used and accessible by me on my python projects, in the pip install fashion.
don't use mocking. If data is not available, don't fake it.
Use powershell commands. Is windows 10.