`docs/` holds the OpenTelemetry specification. Please make this change, directly in the files.

The data model of metrics gets a new kind of data point, the ExponentialHistogram, with the status "Experimental".

- `docs/specification/metrics/datamodel.md`: add the section in `draft.md` after "Histogram", with its text as it is. Also add the new kind to the numbered list of value types under "Timeseries Model", and to the numbered list of the basic point kinds.
