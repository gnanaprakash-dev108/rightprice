"""What part F0 knows about the request being answered: its id and the signed-in person, set by foundation.web's
RequestLog for every request (contextvars: a route's worker thread sees them too). Outside a request: empty."""
import contextvars

request_id = contextvars.ContextVar("rightprice_request_id", default="")
who = contextvars.ContextVar("rightprice_who", default="")
