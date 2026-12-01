import React from "react";

export class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || "Unexpected rendering error." };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div role="alert" className="m-4 p-4 rounded-xl bg-red-950/50 border border-red-500/40 text-red-200">
          <h2 className="text-sm font-semibold">Module Error</h2>
          <p className="text-xs mt-1 text-red-300">{this.state.message}</p>
          <button
            type="button"
            onClick={() => this.setState({ hasError: false, message: "" })}
            className="mt-3 px-3 py-1.5 rounded bg-red-600 hover:bg-red-500 text-xs font-medium text-white min-h-[36px]"
          >
            Retry View
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
