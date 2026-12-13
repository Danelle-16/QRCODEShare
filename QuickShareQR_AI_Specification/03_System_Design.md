# System Design

Desktop UI (PySide6)
        |
 Controller
        |
+------------------------+
| Network Manager        |
| QR Manager             |
| Share Manager          |
| Token Manager          |
| Download Manager       |
| Settings              |
+------------------------+
        |
 FastAPI Server
        |
 Browser (Phone)

Use streaming responses, never load full files into memory.
